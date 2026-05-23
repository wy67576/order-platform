"""
编程代做接单平台 - 安全加固版
Flask应用，支持OPC流水线
安全策略：Cloudflare Access + JWT + 限流 + CSRF
"""
import json, os, hmac, time, secrets, html, re
from datetime import datetime
from collections import defaultdict
from functools import wraps
from flask import Flask, render_template, request, jsonify, session, redirect, url_for, abort, make_response
from quote_agent import QuoteAgent

app = Flask(__name__)

# ============ 安全配置（从环境变量读取） ============
SECRET_KEY = os.environ.get('FLASK_SECRET_KEY')
JWT_SECRET = os.environ.get('JWT_SECRET')
ADMIN_EMAIL = os.environ.get('ADMIN_EMAIL', '')  # Cloudflare Access 验证邮箱

if not SECRET_KEY or not JWT_SECRET:
    raise RuntimeError(
        "必须设置环境变量: FLASK_SECRET_KEY, JWT_SECRET\n"
        "可用命令: "
        "export FLASK_SECRET_KEY=$(python3 -c 'import secrets; print(secrets.token_hex(32))') && "
        "export JWT_SECRET=$(python3 -c 'import secrets; print(secrets.token_hex(32))')"
    )

app.secret_key = SECRET_KEY

# ============ 路径配置 ============
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ORDERS_FILE = os.path.join(BASE_DIR, "orders.json")
TRIGGERS_DIR = os.path.join(BASE_DIR, "order_pipeline")
OUTPUT_DIR = os.path.join(BASE_DIR, "output")
os.makedirs(TRIGGERS_DIR, exist_ok=True)
os.makedirs(OUTPUT_DIR, exist_ok=True)

# ============ 限流 ============
RATE_LIMIT_WINDOW = 60  # 60秒窗口
RATE_LIMIT_MAX = 10     # 最多10次请求
_rate_store = defaultdict(list)  # ip -> [timestamps]

def _rate_limited():
    """检查IP是否超限"""
    ip = request.remote_addr or 'unknown'
    now = time.time()
    window_start = now - RATE_LIMIT_WINDOW
    _rate_store[ip] = [t for t in _rate_store[ip] if t > window_start]
    if len(_rate_store[ip]) >= RATE_LIMIT_MAX:
        return True
    _rate_store[ip].append(now)
    return False

# ============ CSRF ============
def _generate_csrf_token():
    """生成CSRF Token"""
    if '_csrf_token' not in session:
        session['_csrf_token'] = secrets.token_hex(32)
    return session['_csrf_token']

app.jinja_env.globals['csrf_token'] = _generate_csrf_token

def _validate_csrf():
    """验证CSRF Token"""
    token = request.form.get('_csrf_token') or request.headers.get('X-CSRF-Token')
    expected = session.get('_csrf_token')
    if not token or not expected:
        return False
    return hmac.compare_digest(token, expected)

# ============ JWT 认证 ============
def _make_jwt(data, expiry=3600):
    """生成简易JWT"""
    header = json.dumps({"alg": "HS256", "typ": "JWT"}).encode()
    payload = json.dumps({**data, "exp": int(time.time()) + expiry, "iat": int(time.time())}).encode()
    def b64encode(d):
        return secrets.token_urlsafe(0).join(['']) or __import__('base64').urlsafe_b64encode(d).rstrip(b'=').decode()
    b64h = b64encode(header)
    b64p = b64encode(payload)
    sig = hmac.new(JWT_SECRET.encode(), f"{b64h}.{b64p}".encode(), 'sha256').hexdigest()
    return f"{b64h}.{b64p}.{sig}"

def _verify_jwt(token):
    """验证JWT"""
    try:
        parts = token.split('.')
        if len(parts) != 3:
            return None
        b64h, b64p, sig = parts
        expected = hmac.new(JWT_SECRET.encode(), f"{b64h}.{b64p}".encode(), 'sha256').hexdigest()
        if not hmac.compare_digest(sig, expected):
            return None
        import base64
        def b64decode(s):
            pad = 4 - len(s) % 4
            if pad != 4:
                s += '=' * pad
            return json.loads(base64.urlsafe_b64decode(s))
        payload = b64decode(b64p)
        if payload.get('exp', 0) < time.time():
            return None
        return payload
    except Exception:
        return None

def require_admin(f):
    """Admin认证装饰器 — 双层验证"""
    @wraps(f)
    def decorated(*args, **kwargs):
        # 第一层: Cloudflare Access 零信任
        # 如果通过Cloudflare Access访问，Cf-Access-Authenticated-User-Email会被设置
        cf_email = request.headers.get('Cf-Access-Authenticated-User-Email', '')
        if cf_email and (not ADMIN_EMAIL or cf_email == ADMIN_EMAIL):
            return f(*args, **kwargs)
        # 如果Cf-Email存在但不匹配，拒绝
        if cf_email and cf_email != ADMIN_EMAIL:
            return jsonify({'error': 'unauthorized'}), 403

        # 第二层: JWT Token
        auth_header = request.headers.get('Authorization', '')
        if auth_header.startswith('Bearer '):
            token = auth_header[7:]
            payload = _verify_jwt(token)
            if payload and payload.get('role') == 'admin':
                return f(*args, **kwargs)

        # 第三层: Session Token（网页Admin）
        if session.get('admin_authenticated') and session.get('admin_exp', 0) > time.time():
            return f(*args, **kwargs)

        # API请求返回401，网页请求302到登录页
        if request.path.startswith('/api/'):
            return jsonify({'error': 'unauthorized', 'message': '请提供有效认证'}), 401
        return redirect('/admin/login')
    return decorated

# ============ 数据操作 ============
def load_orders():
    if os.path.exists(ORDERS_FILE):
        with open(ORDERS_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    return []

def save_orders(orders):
    with open(ORDERS_FILE, 'w', encoding='utf-8') as f:
        json.dump(orders, f, ensure_ascii=False, indent=2)

def save_order(order):
    """保存单个订单到文件"""
    orders = load_orders()
    orders.append(order)
    save_orders(orders)

def write_pipeline_trigger(order):
    trigger = {
        "order_id": order["id"],
        "name": f"{order['type']}: {order['description'][:50]}",
        "description": order["description"],
        "type": order["type"],
        "contact": order["contact"][:100],  # 截断防滥用
        "created_at": order["created_at"],
        "triggered_at": datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
    }
    path = os.path.join(TRIGGERS_DIR, f"{order['id']}.json")
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(trigger, f, ensure_ascii=False, indent=2)
    return path

def get_pipeline_status(order_id):
    trigger_path = os.path.join(TRIGGERS_DIR, f"{order_id}.json")
    output_dir = os.path.join(OUTPUT_DIR, order_id)
    if os.path.exists(trigger_path):
        return "pending"
    elif os.path.exists(output_dir):
        artifact_path = os.path.join(output_dir, "artifact.json")
        if os.path.exists(artifact_path):
            with open(artifact_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            status = data.get("status", "unknown")
            if status in ("delivered", "completed"):
                return "completed"
            elif status == "delivered_with_issues":
                return "completed_warnings"
            else:
                return "failed"
        return "processing"
    return "waiting"

# ============ 咨询洽谈系统 ============
from consult import (
    create_consultation, add_message, get_consultation,
    get_by_contact, get_all, get_unanswered, close_consultation
)


@app.route('/consult', methods=['GET', 'POST'])
def consult_page():
    """咨询洽谈页面 — 客户发消息，我（AI）回复"""
    if request.method == 'POST':
        if _rate_limited():
            return render_template('consult.html', error='提交过于频繁，请稍后再试'), 429
        if not _validate_csrf():
            return render_template('consult.html', error='安全验证失败，请刷新页面重试'), 400

        name = sanitize_text(request.form.get('name', ''), 50) or '匿名'
        contact = sanitize_text(request.form.get('contact', ''), 200)
        message = sanitize_text(request.form.get('message', ''), 2000)

        if not contact or not message:
            return render_template('consult.html', error='联系方式和问题不能为空'), 400

        # 创建咨询
        order_id = sanitize_text(request.form.get('order_id', ''), 30) or None
        consult = create_consultation(name, contact, message, order_id)
        return redirect(f'/consult/thread/{consult["id"]}')

    return render_template('consult.html')


@app.route('/consult/thread/<consult_id>')
def consult_thread(consult_id):
    """查看咨询线程"""
    consult = get_consultation(consult_id)
    if not consult:
        abort(404)
    return render_template('consult_thread.html', consult=consult)


@app.route('/api/consult/submit', methods=['POST'])
def api_consult_submit():
    """API: 提交咨询消息（客户用）"""
    if _rate_limited():
        return jsonify({'error': '提交过于频繁'}), 429

    data = request.json or {}
    consult_id = sanitize_text(data.get('consult_id', ''), 40)
    message = sanitize_text(data.get('message', ''), 2000)

    if not consult_id or not message:
        return jsonify({'error': '参数不完整'}), 400

    ok = add_message(consult_id, 'customer', message)
    if not ok:
        return jsonify({'error': '咨询不存在'}), 404

    consult = get_consultation(consult_id)
    return jsonify({'success': True, 'consult': consult})


@app.route('/api/consult/search', methods=['POST'])
def api_consult_search():
    """按联系方式查询自己的咨询"""
    contact = sanitize_text((request.json or {}).get('contact', ''), 200)
    if not contact:
        return jsonify({'error': '联系方式不能为空'}), 400
    consults = get_by_contact(contact)
    return jsonify({'consults': consults})


# ============ Admin：咨询管理 ============
@app.route('/admin/consultations')
@require_admin
def admin_consultations():
    consults = get_all()
    return render_template('admin_consultations.html', consults=consults)


@app.route('/api/consult/reply/<consult_id>', methods=['POST'])
@require_admin
def api_consult_reply(consult_id):
    """Admin回复客户咨询"""
    content = sanitize_text((request.json or {}).get('content', ''), 2000)
    if not content:
        return jsonify({'error': '回复内容不能为空'}), 400
    ok = add_message(consult_id, 'agent', content)
    if not ok:
        return jsonify({'error': '咨询不存在'}), 404
    return jsonify({'success': True})


@app.route('/api/consult/close/<consult_id>', methods=['POST'])
@require_admin
def api_consult_close(consult_id):
    close_consultation(consult_id)
    return jsonify({'success': True})


# ============ 输入清洗 ============
def sanitize_text(text, max_len=1000):
    """清洗用户输入：去HTML、截断、去控制字符"""
    if not text:
        return ''
    text = str(text)[:max_len]
    text = html.escape(text, quote=True)
    text = re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f]', '', text)
    return text.strip()

def sanitize_order_data(data):
    """清洗订单表单数据"""
    return {
        'name': sanitize_text(data.get('name', ''), 50) or '匿名',
        'contact': sanitize_text(data.get('contact', ''), 200),
        'type': sanitize_text(data.get('type', '编程'), 20),
        'description': sanitize_text(data.get('description', ''), 2000),
        'budget': sanitize_text(data.get('budget', '面议'), 50),
        'deadline': sanitize_text(data.get('deadline', '协商'), 50),
    }

# ============ 博客功能 ============
POSTS_DIR = os.path.join(BASE_DIR, "posts")

def load_blog_posts():
    """读取posts目录所有文章，按时间倒序"""
    posts = []
    if not os.path.exists(POSTS_DIR):
        return posts
    for f in sorted(os.listdir(POSTS_DIR), reverse=True):
        if f.endswith('.json'):
            fpath = os.path.join(POSTS_DIR, f)
            try:
                with open(fpath, 'r', encoding='utf-8') as fh:
                    data = json.load(fh)
                # build slug from filename
                slug = f.replace('.json', '')
                # extract excerpt (first 120 chars of content, strip markdown)
                content_text = data.get('content', '')
                import re as _re
                excerpt = _re.sub(r'[#*`\[\]\(\)>|-]', '', content_text)[:150].strip() + '...'
                posts.append({
                    'slug': slug,
                    'title': data.get('title', '未命名'),
                    'tags': data.get('tags', []),
                    'created_at': data.get('created_at', ''),
                    'read_time': data.get('read_time', '3分钟'),
                    'excerpt': excerpt,
                })
            except:
                pass
    return posts

import markdown as _md
import re as _re

# ============ 优惠券系统 ============
COUPONS_FILE = os.path.join(BASE_DIR, "coupons.json")

def load_coupons():
    if os.path.exists(COUPONS_FILE):
        with open(COUPONS_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    return {}

def validate_coupon(code, order_amount):
    """验证优惠券，返回 (valid, discount, message)"""
    coupons = load_coupons()
    code = code.strip().upper()
    if code not in coupons:
        return False, 0, "优惠券不存在"
    c = coupons[code]
    # 检查过期
    from datetime import datetime as _dt
    if c.get('expires'):
        try:
            exp = _dt.strptime(c['expires'], '%Y-%m-%d')
            if exp < _dt.now():
                return False, 0, "优惠券已过期"
        except:
            pass
    # 检查使用次数
    if c.get('max_uses') and c.get('used', 0) >= c['max_uses']:
        return False, 0, "优惠券已用完"
    # 检查最低消费
    if order_amount < c.get('min_order', 0):
        return False, 0, f"订单金额需满¥{c['min_order']}才能使用"
    # 计算优惠
    if c['type'] == 'percent':
        discount = int(order_amount * c['value'] / 100)
    else:
        discount = min(c['value'], order_amount)
    return True, discount, f"优惠券已应用，减免¥{discount}"

def use_coupon(code):
    """标记优惠券已被使用"""
    coupons = load_coupons()
    code = code.strip().upper()
    if code in coupons:
        coupons[code]['used'] = coupons[code].get('used', 0) + 1
        with open(COUPONS_FILE, 'w', encoding='utf-8') as f:
            json.dump(coupons, f, ensure_ascii=False, indent=4)
        return True
    return False

@app.route('/blog')
def blog_list():
    posts = load_blog_posts()
    return render_template('blog.html', posts=posts)

@app.route('/blog/<slug>')
def blog_post(slug):
    json_path = os.path.join(POSTS_DIR, f"{slug}.json")
    if not os.path.exists(json_path):
        # try finding by partial match
        for f in os.listdir(POSTS_DIR):
            if f.endswith('.json') and slug in f:
                json_path = os.path.join(POSTS_DIR, f)
                break
        else:
            abort(404)
    with open(json_path, 'r', encoding='utf-8') as fh:
        data = json.load(fh)
    # convert markdown to HTML
    html_content = _md.markdown(
        data.get('content', ''),
        extensions=['fenced_code', 'tables', 'codehilite']
    )
    # clean up the markdown-generated markup
    html_content = _re.sub(r'<h1>', '<h2>', html_content)
    html_content = _re.sub(r'</h1>', '</h2>', html_content)
    post = {
        'slug': slug,
        'title': data.get('title', '未命名'),
        'tags': data.get('tags', []),
        'created_at': data.get('created_at', ''),
        'read_time': data.get('read_time', '3分钟'),
        'html_content': html_content,
    }
    return render_template('blog_post.html', post=post)


@app.route('/sitemap.xml')
def sitemap():
    """SEO站点地图"""
    pages = []
    pages.append({'loc': '/', 'lastmod': '2026-05-23', 'changefreq': 'weekly', 'priority': '1.0'})
    pages.append({'loc': '/order', 'lastmod': '2026-05-23', 'changefreq': 'monthly', 'priority': '0.8'})
    pages.append({'loc': '/blog', 'lastmod': '2026-05-23', 'changefreq': 'daily', 'priority': '0.9'})
    pages.append({'loc': '/pricing', 'lastmod': '2026-05-23', 'changefreq': 'weekly', 'priority': '0.8'})
    pages.append({'loc': '/cases', 'lastmod': '2026-05-23', 'changefreq': 'weekly', 'priority': '0.7'})
    pages.append({'loc': '/faq', 'lastmod': '2026-05-23', 'changefreq': 'monthly', 'priority': '0.6'})
    for p in load_blog_posts():
        pages.append({
            'loc': f"/blog/{p['slug']}",
            'lastmod': p['created_at'][:10] if p['created_at'] else '2026-05-23',
            'changefreq': 'monthly',
            'priority': '0.7'
        })
    xml = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
    for p in pages:
        xml += f"  <url>\n    <loc>https://savings-profit-newly-milton.trycloudflare.com{p['loc']}</loc>\n    <lastmod>{p['lastmod']}</lastmod>\n    <changefreq>{p['changefreq']}</changefreq>\n    <priority>{p['priority']}</priority>\n  </url>\n"
    xml += '</urlset>'
    return xml, 200, {'Content-Type': 'application/xml'}


@app.route('/robots.txt')
def robots():
    return "User-agent: *\nAllow: /\nSitemap: https://savings-profit-newly-milton.trycloudflare.com/sitemap.xml\n", 200, {'Content-Type': 'text/plain'}


@app.route('/pricing')
def pricing():
    return render_template('pricing.html')


@app.route('/cases')
def cases():
    return render_template('cases.html')


@app.route('/faq')
def faq():
    return render_template('faq.html')


@app.route('/api/coupon/validate', methods=['POST'])
def api_coupon_validate():
    """验证优惠券（用于下单页即时验证）"""
    code = request.json.get('code', '') if request.json else request.form.get('code', '')
    order_amount = float(request.json.get('amount', 0)) if request.json else 0
    valid, discount, msg = validate_coupon(code, order_amount)
    return jsonify({'valid': valid, 'discount': discount, 'message': msg})


@app.route('/api/coupons/active')
def api_coupons_active():
    """获取当前可用优惠券列表（展示用）"""
    coupons = load_coupons()
    now = __import__('datetime').datetime.now()
    active = []
    for code, c in coupons.items():
        try:
            exp = __import__('datetime').datetime.strptime(c['expires'], '%Y-%m-%d')
            if exp < now:
                continue
        except:
            pass
        max_uses = c.get('max_uses', 0)
        used = c.get('used', 0)
        if max_uses and used >= max_uses:
            continue
        active.append({
            'code': code,
            'description': c['description'],
            'expires': c['expires'],
        })
    return jsonify(active)


# ============ 路由：公共页面 ============

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/order', methods=['GET', 'POST'])
def order_page():
    if request.method == 'POST':
        # 限流检查
        if _rate_limited():
            return render_template('order.html', error='提交过于频繁，请稍后再试'), 429

        # CSRF验证
        if not _validate_csrf():
            return render_template('order.html', error='安全验证失败，请刷新页面重试'), 400

        data = sanitize_order_data(request.form)
        order = {
            'id': datetime.now().strftime('%Y%m%d%H%M%S'),
            **data,
            'status': '待处理',
            'pipeline_status': 'waiting',
            'created_at': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'quote': None,
        }
        save_order(order)

        # 即时报价
        quote_result = None
        try:
            agent = QuoteAgent()
            quote_result = agent.analyze(data['description'], customer_name=data['name'])
            orders = load_orders()
            for o in orders:
                if o['id'] == order['id']:
                    o['quote'] = quote_result['quote_json']
                    break
            save_orders(orders)
            order['quote'] = quote_result['quote_json']
        except Exception as e:
            print(f'⚠️ 报价生成失败: {e}')

        return render_template('success.html', order=order, quote=quote_result)
    return render_template('order.html')

# ============ API：客户确认付款（公开，轻量） ============

# ============ 支付：PayJS 集成 ============
import payjs as _payjs

@app.route('/api/pay/<order_id>/create', methods=['GET'])
def api_pay_create(order_id):
    """为订单创建 PayJS 支付二维码"""
    if not _payjs.CONFIG_ENABLED:
        return jsonify({'error': '支付通道未启用，请手动付款', 'manual': True})

    orders = load_orders()
    found = None
    for o in orders:
        if o['id'] == order_id:
            found = o
            break
    if not found:
        return jsonify({'error': '订单不存在'}), 404

    # 计算金额（分）
    amount_fen = 0
    if found.get('quote') and found['quote'].get('quote', {}).get('subtotal'):
        amount_fen = int(found['quote']['quote']['subtotal'] * 100)
    # 如果已有部分付款，只需付剩余
    if found.get('total_paid', 0) > 0 and amount_fen > 0:
        remaining = int((found['quote']['quote']['subtotal'] - found['total_paid']) * 100)
        if remaining > 0:
            amount_fen = remaining
    if amount_fen < 1:
        amount_fen = 100  # 保底1元

    # 回调地址
    host = request.host_url.rstrip('/')
    notify_url = f"{host}/api/pay/notify"

    result = _payjs.native_pay(
        total_fee=amount_fen,
        out_trade_no=order_id,
        notify_url=notify_url,
        body=f"编程代做 - {found.get('description', '')[:20]}"
    )

    if result.get('return_code') == 1:
        return jsonify({
            'success': True,
            'qrcode': result['qrcode'],       # data:image/base64
            'payjs_order_id': result['payjs_order_id'],
            'total_fee': amount_fen,
        })
    else:
        return jsonify({
            'error': result.get('return_msg', '支付创建失败'),
            'manual': True,
        })


@app.route('/api/pay/notify', methods=['POST'])
def api_pay_notify():
    """PayJS 支付异步回调"""
    params = dict(request.form)
    if not _payjs.verify_notify(params):
        return "sign fail"

    out_trade_no = params.get('out_trade_no', '')
    total_fee = int(params.get('total_fee', 0))
    payjs_order_id = params.get('payjs_order_id', '')
    paid_time = params.get('paid_time', '')

    if not out_trade_no:
        return "fail"

    orders = load_orders()
    found = None
    for o in orders:
        if o['id'] == out_trade_no:
            found = o
            break

    if not found:
        return "order not found"

    amount_yuan = total_fee / 100.0
    now = datetime.now().strftime('%Y-%m-%d %H:%M:%S')

    if 'payments' not in found:
        found['payments'] = []
    found['payments'].append({
        'amount': amount_yuan,
        'paid_at': now,
        'payjs_order_id': payjs_order_id,
        'paid_time': paid_time,
        'channel': 'payjs',
    })

    total_paid = sum(p['amount'] for p in found['payments'])
    found['payment_confirmed'] = True
    found['payment_confirmed_at'] = now
    found['total_paid'] = total_paid

    quote_amount = 0
    if found.get('quote') and found['quote'].get('quote', {}).get('subtotal'):
        quote_amount = found['quote']['quote']['subtotal']
    found['remaining'] = max(0, quote_amount - total_paid)

    save_orders(orders)

    # 写入触发文件
    os.makedirs(os.path.join(BASE_DIR, 'triggers'), exist_ok=True)
    trigger_path = os.path.join(BASE_DIR, 'triggers', f'{out_trade_no}_paid.trigger')
    with open(trigger_path, 'w') as f:
        f.write(f'paid_at: {now}\npaid_amount: {amount_yuan}\ntotal_paid: {total_paid}\nquote: {quote_amount}\nchannel: payjs\n')

    return "success"


@app.route('/api/pay/<order_id>/status', methods=['GET'])
def api_pay_status(order_id):
    """查询支付状态"""
    orders = load_orders()
    for o in orders:
        if o['id'] == order_id:
            return jsonify({
                'payment_confirmed': o.get('payment_confirmed', False),
                'total_paid': o.get('total_paid', 0),
                'remaining': o.get('remaining', 0),
            })
    return jsonify({'error': '订单不存在'}), 404


@app.route('/api/order/<order_id>/confirm-payment', methods=['POST'])
def api_confirm_payment(order_id):
    """客户付款后点击'我已付款'，记录实际付款金额+累计"""
    orders = load_orders()
    found = None
    for o in orders:
        if o['id'] == order_id:
            found = o
            break
    if not found:
        return jsonify({'error': '订单不存在'}), 404

    # 从请求中读取实际付款金额
    amount = 0
    if request.json and 'amount' in request.json:
        try:
            amount = float(request.json['amount'])
        except (TypeError, ValueError):
            pass
    elif request.form and 'amount' in request.form:
        try:
            amount = float(request.form['amount'])
        except (TypeError, ValueError):
            pass

    if amount <= 0:
        return jsonify({'error': '请输入实际付款金额'}), 400

    # 初始化累计付款记录
    if 'payments' not in found:
        found['payments'] = []
    now = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    found['payments'].append({
        'amount': amount,
        'paid_at': now,
    })

    # 计算总已付
    total_paid = sum(p['amount'] for p in found['payments'])
    quote_amount = 0
    if found.get('quote') and found['quote'].get('quote', {}).get('subtotal'):
        quote_amount = found['quote']['quote']['subtotal']

    found['payment_confirmed'] = True
    found['payment_confirmed_at'] = now
    found['total_paid'] = total_paid
    found['remaining'] = max(0, quote_amount - total_paid)
    found['status'] = '待确认'  # 等商家确认收款后才开工

    save_orders(orders)

    # 不自动启动流水线 — 等商家确认收款

    msg = f'已确认付款 ¥{amount:.0f}'
    if quote_amount > 0 and total_paid < quote_amount:
        msg += f'，还差 ¥{found["remaining"]:.0f} 即可付清'
    else:
        msg += '，全额付清，准备开工！'

    return jsonify({'success': True, 'order_id': order_id, 'message': msg,
                    'total_paid': total_paid, 'remaining': found['remaining'],
                    'quote': quote_amount})

# ============ 路由：Admin 登录 ============

@app.route('/admin/login', methods=['GET', 'POST'])
def admin_login():
    """Admin登录页面 — 备用登录（主认证靠Cloudflare Access）"""
    error = None
    if request.method == 'POST':
        pwd = request.form.get('password', '')
        expected = os.environ.get('ADMIN_PASSWORD', '')
        if expected and hmac.compare_digest(pwd, expected):
            session['admin_authenticated'] = True
            session['admin_exp'] = time.time() + 86400  # 24小时
            return redirect('/admin')
        error = '密码错误'
    return render_template('login.html', error=error)

# ============ 路由：Admin（Cloudflare Access 保护） ============

@app.route('/admin')
@require_admin
def admin():
    orders = load_orders()
    for order in orders:
        order['pipeline_status'] = get_pipeline_status(order['id'])
    from finance import get_summary
    finance = get_summary()
    return render_template('admin.html', orders=orders, finance=finance)

@app.route('/admin/logout')
def admin_logout():
    session.clear()
    return redirect('/')

# ============ API（Admin认证） ============

@app.route('/api/orders')
@require_admin
def api_orders():
    orders = load_orders()
    for order in orders:
        order['pipeline_status'] = get_pipeline_status(order['id'])
    return jsonify(orders)

@app.route('/api/pipeline/trigger/<order_id>', methods=['POST'])
@require_admin
def api_trigger_pipeline(order_id):
    orders = load_orders()
    order = next((o for o in orders if o['id'] == order_id), None)
    if not order:
        return jsonify({'success': False, 'error': '订单不存在'})
    write_pipeline_trigger(order)
    order['status'] = '已开工'
    save_orders(orders)
    return jsonify({'success': True, 'message': f'已触发流水线: {order_id}'})

# Admin确认收款 → 启动流水线
@app.route('/api/admin/verify-payment/<order_id>', methods=['POST'])
@require_admin
def api_admin_verify_payment(order_id):
    orders = load_orders()
    order = next((o for o in orders if o['id'] == order_id), None)
    if not order:
        return jsonify({'success': False, 'error': '订单不存在'})
    if order.get('status') != '待确认':
        return jsonify({'success': False, 'error': '订单状态不是待确认，无法收款确认'})
    order['status'] = '已收款'
    order['verified_by_admin'] = True
    order['verified_at'] = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    save_orders(orders)
    # 确认收款后启动流水线
    write_pipeline_trigger(order)
    order['status'] = '已开工'
    save_orders(orders)
    return jsonify({'success': True, 'message': f'已确认收款，流水线启动: {order_id}'})

# 公开的流水线状态（仅返回有限信息，通过order_id）——供success.html轮询
@app.route('/api/pipeline/status/<order_id>')
def api_pipeline_status(order_id):
    # 安全：只返回状态和review摘要，不返回完整产出
    status = get_pipeline_status(order_id)
    result = {'order_id': order_id, 'status': status}
    if status in ("completed", "completed_warnings"):
        artifact_path = os.path.join(OUTPUT_DIR, order_id, "artifact.json")
        if os.path.exists(artifact_path):
            with open(artifact_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            result['review'] = str(data.get('review_result', ''))[:200]
    elif status == "failed":
        artifact_path = os.path.join(OUTPUT_DIR, order_id, "artifact.json")
        if os.path.exists(artifact_path):
            with open(artifact_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            result['error'] = str(data.get('builder_output', '未知错误'))[:200]
    return jsonify(result)

@app.route('/api/auth/token', methods=['POST'])
def api_auth_token():
    """获取JWT Token（用于外部API调用）"""
    pwd = (request.json or {}).get('password', '')
    expected = os.environ.get('ADMIN_PASSWORD', '')
    if not expected:
        return jsonify({'error': '未配置API密码'}), 500
    if not hmac.compare_digest(pwd, expected):
        return jsonify({'error': '密码错误'}), 401
    token = _make_jwt({"role": "admin"}, expiry=3600)
    return jsonify({'token': token, 'expires_in': 3600})

# ============ API：财务（Admin认证） ============
from finance import get_summary, add_order, mark_paid, mark_delivered

@app.route('/api/finance/summary')
@require_admin
def api_finance_summary():
    return jsonify(get_summary())

@app.route('/api/finance/order/<order_id>/paid', methods=['POST'])
@require_admin
def api_finance_paid(order_id):
    amount = (request.json or {}).get('amount', 0)
    mark_paid(order_id, float(amount))
    return jsonify({'success': True, 'order_id': order_id, 'amount': amount})

@app.route('/api/finance/order/<order_id>/deliver', methods=['POST'])
@require_admin
def api_finance_deliver(order_id):
    cost = (request.json or {}).get('cost', 0)
    mark_delivered(order_id, float(cost))
    return jsonify({'success': True, 'order_id': order_id})

# ============ 404处理 ============
@app.errorhandler(404)
def not_found(e):
    if request.path.startswith('/api/'):
        return jsonify({'error': 'not_found'}), 404
    return render_template('404.html'), 404


# ============ 启动 ============
if __name__ == '__main__':
    os.makedirs(os.path.join(BASE_DIR, 'templates'), exist_ok=True)
    print(f"""
    ╔══════════════════════════════════════════════════╗
    ║  OPC 接单平台 🔒 安全模式                        ║
    ║                                                  ║
    ║  ✅ debug=OFF   ✅ 限流 ON   ✅ CSRF ON         ║
    ║  ✅ JWT认证    ✅ 输入清洗  ✅ 危险功能已删除    ║
    ║                                                  ║
    ║  本地: http://localhost:5000                     ║
    ║  Admin需登录或Cloudflare Access                  ║
    ╚══════════════════════════════════════════════════╝
    """)
    app.run(debug=False, host='0.0.0.0', port=5000)
