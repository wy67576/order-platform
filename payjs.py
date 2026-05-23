"""
PayJS 支付集成模块
文档: https://help.payjs.cn/
使用前需注册 https://payjs.cn 获取商户号(mchid)和密钥(key)

配置方式（环境变量）:
  PAYJS_MCHID=你的商户号
  PAYJS_KEY=你的通信密钥
"""
import hashlib, json, os
from urllib.parse import urlencode
from urllib.request import Request, urlopen

API_NATIVE = "https://payjs.cn/api/native"
API_CHECK = "https://payjs.cn/api/check"
API_MICROPAY = "https://payjs.cn/api/micropay"
API_CASHIER = "https://payjs.cn/api/cashier"
API_JSAPI = "https://payjs.cn/api/jsapi"

CONFIG_ENABLED = False
CONFIG_MCHID = ""
CONFIG_KEY = ""


def _init():
    global CONFIG_ENABLED, CONFIG_MCHID, CONFIG_KEY
    mchid = os.environ.get("PAYJS_MCHID", "")
    key = os.environ.get("PAYJS_KEY", "")
    if mchid and key:
        CONFIG_ENABLED = True
        CONFIG_MCHID = mchid
        CONFIG_KEY = key


def _sign(params: dict) -> str:
    """PayJS 签名算法：param排序 + key=商户密钥 → MD5 大写"""
    sorted_keys = sorted(params.keys())
    raw = "&".join(f"{k}={params[k]}" for k in sorted_keys)
    raw += f"&key={CONFIG_KEY}"
    return hashlib.md5(raw.encode("utf-8")).hexdigest().upper()


def _post(url: str, params: dict) -> dict:
    """POST JSON 或表单到 PayJS"""
    data = urlencode(params).encode("utf-8")
    req = Request(url, data=data, headers={
        "Content-Type": "application/x-www-form-urlencoded",
    })
    try:
        resp = urlopen(req, timeout=15)
        body = resp.read().decode("utf-8")
        return json.loads(body)
    except Exception as e:
        return {"return_code": 0, "return_msg": f"请求异常: {e}"}


def native_pay(total_fee: int, out_trade_no: str, notify_url: str = "",
               body: str = "") -> dict:
    """
    扫码支付（Native）
    :param total_fee: 金额（分），例如 100 = 1元
    :param out_trade_no: 商户订单号（商户唯一）
    :param notify_url: 异步通知地址
    :param body: 订单标题
    :return: {"return_code": 1, "qrcode": "data:image/...", "payjs_order_id": "...", ...}
            或 {"return_code": 0, "return_msg": "错误信息"}
    """
    if not CONFIG_ENABLED:
        return {"return_code": 0, "return_msg": "PayJS 未配置（请设置 PAYJS_MCHID 和 PAYJS_KEY）"}
    if total_fee < 1:
        return {"return_code": 0, "return_msg": "金额必须 ≥ 1分（0.01元）"}
    params = {
        "mchid": CONFIG_MCHID,
        "total_fee": total_fee,
        "out_trade_no": out_trade_no,
    }
    if notify_url:
        params["notify_url"] = notify_url
    if body:
        params["body"] = body
    params["sign"] = _sign(params)
    return _post(API_NATIVE, params)


def check_pay(payjs_order_id: str) -> dict:
    """
    查询订单支付状态
    :param payjs_order_id: PayJS 订单号
    :return: {"return_code": 1, "status": 0/1, ...}
    """
    if not CONFIG_ENABLED:
        return {"return_code": 0, "return_msg": "PayJS 未配置"}
    params = {
        "payjs_order_id": payjs_order_id,
    }
    params["sign"] = _sign(params)
    return _post(API_CHECK, params)


def verify_notify(params: dict) -> bool:
    """
    验证 PayJS 异步通知签名
    :param params: 回调 POST 参数（dict）
    :return: True=签名有效
    """
    if not CONFIG_KEY:
        return False
    received_sign = params.pop("sign", "")
    params["sign"] = _sign(params)
    return received_sign == params["sign"]


# 启动时初始化
_init()
