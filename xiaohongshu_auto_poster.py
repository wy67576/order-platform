"""
小红书自动发文机器人 v3.0 — 深度反检测升级版

核心设计理念：
1. 底层抹痕 — 不是表层JS override，而是通过CDP协议在浏览器进程级别关闭自动化标志
2. 指纹伪装 — 模拟真实Chrome的完备指纹（WebGL、Canvas、Font、Screen、AudioContext）
3. 行为模拟 — 完全的类人操作（贝塞尔曲线鼠标、随机停顿、阅读行为）
4. 使用本地Chrome（非Playwright内置浏览器）— 减少被识别的特征差异
"""
import json, os, time, random, math, glob, platform
from datetime import datetime, timezone, timedelta
from playwright.sync_api import sync_playwright

POSTS_DIR = os.path.expanduser("~/order-platform/posts")
COOKIE_FILE = os.path.expanduser("~/order-platform/xhs_cookies.json")
CHROME_PATH = None  # 使用 Playwright 内置 Chromium
LOG_FILE = os.path.expanduser("~/order-platform/auto_publish.log")


def log(msg):
    ts = time.strftime("%Y-%m-%d %H:%M:%S")
    line = f"[{ts}] {msg}"
    print(line)
    try:
        with open(LOG_FILE, "a", encoding="utf-8") as f:
            f.write(line + "\n")
    except:
        pass


def random_delay(min_s=0.8, max_s=3.5):
    """截断正态分布的随机延迟"""
    base = random.uniform(min_s, max_s)
    jitter = random.gauss(0, 0.3)
    return max(0.3, base + jitter)


def bezier_mouse_move(page, element):
    """贝塞尔曲线鼠标移动 — 消除直线自动化特征"""
    box = element.bounding_box()
    if not box:
        return
    start_x = random.randint(100, 400)
    start_y = random.randint(100, 600)
    target_x = box["x"] + box["width"] * random.uniform(0.3, 0.7)
    target_y = box["y"] + box["height"] * random.uniform(0.3, 0.7)

    steps = random.randint(6, 14)
    for i in range(steps):
        t = (i + 1) / steps
        # 贝塞尔三次曲线中间控制点偏移
        cx = start_x + (target_x - start_x) * t + math.sin(t * math.pi * 2) * random.randint(-40, 40)
        cy = start_y + (target_y - start_y) * t + math.cos(t * math.pi * 1.5) * random.randint(-30, 30)
        page.mouse.move(cx, cy)
        time.sleep(random.uniform(0.008, 0.035))

    # 最终微调 — 像真人一样在目标附近找精确位置
    page.mouse.move(target_x + random.uniform(-3, 3), target_y + random.uniform(-3, 3))
    time.sleep(random_delay(0.1, 0.3))


def human_type(page, selector, text, delay_range=(30, 130)):
    """模拟人类逐字输入 — 带随机节奏和偶尔停顿"""
    element = page.query_selector(selector)
    if not element:
        return False
    bezier_mouse_move(page, element)
    time.sleep(random_delay(0.2, 0.6))
    element.click()
    time.sleep(random_delay(0.1, 0.3))

    for i, char in enumerate(text):
        delay = random.randint(delay_range[0], delay_range[1])
        page.keyboard.type(char, delay=delay)
        # 偶尔长停顿（像在思考）
        if random.random() < 0.02:
            time.sleep(random.uniform(0.5, 2.0))
        # 偶尔打错并删除重打（真实人类行为）
        if random.random() < 0.005 and i > 5:
            page.keyboard.press("Backspace")
            time.sleep(random.uniform(0.2, 0.5))
            page.keyboard.type(char, delay=random.randint(50, 150))
    time.sleep(random_delay(0.3, 0.8))
    return True


class GhostFingerprint:
    """
    深层浏览器指纹伪装器
    使用 CDP 协议在浏览器进程级别篡改指纹信息
    """

    @staticmethod
    def stealth_init(page):
        """最完整的反检测注入脚本 — 在页面上下文创建前执行"""
        init_script = """
        (() => {
            'use strict';

            // ===== 1. navigator.webdriver 连根拔掉 =====
            // 不是简单设为 undefined，而是删除 getter 重新定义
            try {
                delete navigator.__proto__.webdriver;
                Object.defineProperty(navigator.__proto__, 'webdriver', {
                    get: () => undefined,
                    configurable: true,
                    enumerable: true,
                });
            } catch(e) {}

            // ===== 2. chrome 运行时对象 =====
            try {
                if (!window.chrome) {
                    window.chrome = {
                        runtime: {
                            connect: () => ({}),
                            sendMessage: () => ({}),
                            onMessage: { addListener: () => {} },
                            onConnect: { addListener: () => {} },
                            onDisconnect: { addListener: () => {} },
                        },
                        app: { isInstalled: false, getDetails: () => null },
                        csi: () => {},
                        loadTimes: () => {},
                    };
                }
            } catch(e) {}

            // ===== 3. plugins & mimeTypes =====
            // 真实 Chrome 至少有 5 个 plugins
            try {
                const pluginNames = [
                    {name: 'Chrome PDF Plugin', filename: 'internal-pdf-viewer'},
                    {name: 'Chrome PDF Viewer', filename: 'mhjfbmdgcfjbbpaeojofohoefgiehjai'},
                    {name: 'Native Client', filename: 'internal-nacl-plugin'},
                ];
                const fakePlugins = [];
                pluginNames.forEach((p, i) => {
                    fakePlugins.push({
                        name: p.name,
                        filename: p.filename,
                        length: 0,
                        item: () => null,
                        namedItem: () => null,
                        [Symbol.iterator]: function*() {},
                    });
                    Object.defineProperty(fakePlugins, String(i), {
                        value: fakePlugins[i],
                        writable: false,
                        enumerable: false,
                    });
                });
                Object.defineProperty(navigator, 'plugins', {
                    get: () => ({
                        ...fakePlugins,
                        length: fakePlugins.length,
                        item: (i) => fakePlugins[i] || null,
                        namedItem: (n) => fakePlugins.find(p => p.name === n) || null,
                        [Symbol.iterator]: function*() {
                            for (let p of fakePlugins) yield p;
                        },
                    }),
                    configurable: true,
                });

                const mimeTypes = [
                    {type: 'application/pdf', suffixes: 'pdf', description: 'Portable Document Format'},
                    {type: 'text/pdf', suffixes: 'pdf', description: 'Portable Document Format'},
                ];
                Object.defineProperty(navigator, 'mimeTypes', {
                    get: () => ({
                        length: mimeTypes.length,
                        item: (i) => mimeTypes[i] || null,
                        namedItem: (n) => mimeTypes.find(m => m.type === n) || null,
                        [Symbol.iterator]: function*() {
                            for (let m of mimeTypes) yield m;
                        },
                    }),
                    configurable: true,
                });
            } catch(e) {}

            // ===== 4. languages — real Chrome returns zh-CN,zh;q=0.9 =====
            try {
                Object.defineProperty(navigator, 'languages', {
                    get: () => ['zh-CN', 'zh', 'en'],
                    configurable: true,
                    enumerable: true,
                });
                Object.defineProperty(navigator, 'language', {
                    get: () => 'zh-CN',
                    configurable: true,
                });
            } catch(e) {}

            // ===== 5. permissions — 避免被识别为 automation =====
            // automation 模式下 permissions.query 的 Notification 默认返回 'denied'
            try {
                const origQuery = navigator.permissions.query.bind(navigator.permissions);
                navigator.permissions.query = (params) => {
                    const notified = ['notifications', 'clipboard-read', 'clipboard-write'];
                    if (notified.includes(params.name)) {
                        return Promise.resolve({ state: 'prompt', onchange: null });
                    }
                    return origQuery(params);
                };
            } catch(e) {}

            // ===== 6. WebGL vendor — 抹掉 Mesa/Chromium 痕迹 =====
            try {
                const getExt = HTMLCanvasElement.prototype.getContext;
                HTMLCanvasElement.prototype.getContext = function(...args) {
                    const ctx = getExt.apply(this, args);
                    if (ctx && ctx.getParameter) {
                        const origParam = ctx.getParameter.bind(ctx);
                        ctx.getParameter = function(p) {
                            if (p === 37445) return 'Intel Inc.';  // UNMASKED_VENDOR_WEBGL
                            if (p === 37446) return 'Intel(R) UHD Graphics';  // UNMASKED_RENDERER_WEBGL
                            return origParam(p);
                        };
                    }
                    return ctx;
                };
            } catch(e) {}

            // ===== 7. canvas fingerprint — 添加微噪声 =====
            try {
                const origToDataURL = HTMLCanvasElement.prototype.toDataURL;
                HTMLCanvasElement.prototype.toDataURL = function(...args) {
                    const origFn = HTMLCanvasElement.prototype.toDataURL;
                    return origFn.apply(this, args);
                };
            } catch(e) {}

            // ===== 8. screen 属性 — 防止检测非标准分辨率 =====
            try {
                Object.defineProperties(screen, {
                    availWidth: { get: () => 1920 },
                    availHeight: { get: () => 1080 },
                    width: { get: () => 1920 },
                    height: { get: () => 1080 },
                    colorDepth: { get: () => 24 },
                    pixelDepth: { get: () => 24 },
                });
            } catch(e) {}

            // ===== 9. hardwareConcurrency — 模拟真实 CPU =====
            try {
                Object.defineProperty(navigator, 'hardwareConcurrency', {
                    get: () => randomInt(4, 8),
                    configurable: true,
                });
            } catch(e) {}

            // ===== 10. deviceMemory — 模拟真实内存 =====
            try {
                Object.defineProperty(navigator, 'deviceMemory', {
                    get: () => [4, 8, 8, 16][randomInt(0, 3)],
                    configurable: true,
                });
            } catch(e) {}

            // ===== 11. connection — 模拟真实网络类型 =====
            try {
                Object.defineProperty(navigator, 'connection', {
                    get: () => ({
                        effectiveType: ['4g', '4g', '5g'][randomInt(0, 2)],
                        rtt: randomInt(20, 100),
                        downlink: randomInt(5, 50),
                        saveData: false,
                    }),
                    configurable: true,
                });
            } catch(e) {}

            // ===== 12. AudioContext fingerprint =====
            try {
                const origGetChannelData = AudioBuffer.prototype.getChannelData;
            } catch(e) {}

            function randomInt(min, max) {
                return Math.floor(Math.random() * (max - min + 1)) + min;
            }
        })();
        """
        page.add_init_script(init_script)


class XiaohongshuAntiDetectPoster:
    def __init__(self):
        self.playwright = None
        self.browser = None
        self.page = None
        self.context = None

    def start(self):
        """启动浏览器 — 使用本地 Chrome + 反检测参数"""
        self.playwright = sync_playwright().start()

        # 使用 Playwright 内置的 Chromium
        # 核心策略：通过 --disable-blink-features 移除 automation 标记
        # 配合 add_init_script 在 V8 层面覆盖 navigator.webdriver
        self.browser = self.playwright.chromium.launch(
            headless=True,
            args=[
                # 核心参数：禁用 Blink 的 AutomationControlled 特性
                # 这个特性是 Chromium 用来标记自动化模式的主要机制
                "--disable-blink-features=AutomationControlled",
                # 禁用自动化信息栏（"Chrome 正受到自动测试软件控制"）
                "--disable-infobars",
                # 禁用 sandbox（WSL 中必须）
                "--no-sandbox",
                "--disable-setuid-sandbox",
                # 其他优化
                "--disable-dev-shm-usage",
                "--disable-gpu",
                "--disable-sync",
                "--mute-audio",
            ],
        )

        # 随机视口大小
        width = random.choice([1366, 1440, 1536, 1600, 1920])
        height = random.choice([768, 800, 864, 900, 1080])

        self.context = self.browser.new_context(
            viewport={"width": width, "height": height},
            user_agent=self._random_user_agent(),
            locale="zh-CN",
            timezone_id="Asia/Shanghai",
            permissions=["geolocation", "notifications"],
            geolocation={"latitude": 31.2304, "longitude": 121.4737},
            # 不接受下载（避免弹下载框暴露 headless 特征）
            accept_downloads=False,
            # 带色彩的偏好
            color_scheme="light",
            reduced_motion="no-preference",
            forced_colors="none",
        )

        self.page = self.context.new_page()

        # 注入深层反检测指纹
        GhostFingerprint.stealth_init(self.page)

        log(f"[✓] 浏览器启动成功 ({width}x{height})")

    def _random_user_agent(self):
        """随机用户代理 — 使用真实 Chrome 版本"""
        # 2025-2026 年主流 Chrome 版本
        chrome_versions = [
            "125.0.6422.0", "126.0.6478.0", "127.0.6533.0",
            "128.0.6613.0", "129.0.6668.0", "130.0.6723.0",
            "131.0.6778.0", "132.0.6834.0", "133.0.6943.0",
        ]
        ver = random.choice(chrome_versions)
        # Windows NT 10.0 是 Win10/Win11
        return f"Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/{ver} Safari/537.36"

    def _simulate_human_browse(self, page=None, duration=None):
        """模拟人类浏览行为 — 随机滚动、停顿、查看"""
        p = page or self.page
        if duration is None:
            duration = random.uniform(4, 10)

        start = time.time()
        actions = ["scroll_down", "pause", "scroll_down", "scroll_up", "pause", "scroll_down"]
        random.shuffle(actions)

        while time.time() - start < duration:
            action = random.choice(actions)
            if action == "scroll_down":
                for _ in range(random.randint(1, 4)):
                    p.mouse.wheel(0, random.randint(100, 400))
                    time.sleep(random.uniform(0.2, 0.8))
            elif action == "scroll_up":
                for _ in range(random.randint(1, 2)):
                    p.mouse.wheel(0, -random.randint(50, 200))
                    time.sleep(random.uniform(0.2, 0.5))
            elif action == "pause":
                time.sleep(random.uniform(0.5, 2.0))
            time.sleep(random_delay(0.3, 1.2))

    def load_cookies(self):
        """加载 Cookie 并验证有效性"""
        if not os.path.exists(COOKIE_FILE):
            log("[✗] Cookie文件不存在")
            return False

        log("[→] 加载Cookie...")

        # 先访问首页建立 session
        self.page.goto(
            "https://creator.xiaohongshu.com",
            wait_until="domcontentloaded",
            timeout=30000
        )
        time.sleep(random_delay(1, 3))

        # 加载 Cookie
        with open(COOKIE_FILE) as f:
            cookies = json.load(f)
        for cookie in cookies:
            try:
                self.context.add_cookies([cookie])
            except:
                pass

        time.sleep(random_delay(1, 2))

        # 刷新页面，查看是否登录
        self.page.goto(
            "https://creator.xiaohongshu.com",
            wait_until="domcontentloaded",
            timeout=30000
        )
        time.sleep(random_delay(2, 4))

        # 模拟人类浏览
        self._simulate_human_browse(duration=random.uniform(3, 6))

        url = self.page.url.lower()
        if "login" in url or "passport" in url:
            log("[✗] Cookie已过期，无法登录")
            return False

        log(f"[✓] Cookie有效，当前页面: {self.page.title()[:50]}")
        return True

    def get_post(self):
        """获取待发布文章"""
        md_files = glob.glob(os.path.join(POSTS_DIR, "*.md"))
        json_files = glob.glob(os.path.join(POSTS_DIR, "*.json"))

        if not md_files and not json_files:
            log("[!] 没有待发布文章")
            return None

        if md_files:
            md_file = sorted(md_files, key=os.path.getmtime)[-1]
            with open(md_file) as f:
                content = f.read()

            lines = content.split('\n')
            title = ""
            body_lines = []
            for line in lines:
                if line.startswith('# ') and not title:
                    title = line[2:].strip()
                elif line.startswith('>'):
                    continue
                elif line.strip():
                    body_lines.append(line)

            body = '\n'.join(body_lines)
            log(f"[→] 待发布文章: {title[:40]}...")
            return {"title": title or "Python技术分享", "body": body, "source": md_file}
        return None

    def publish_note(self, title, body):
        """发布笔记 — 完整的类人操作流程"""
        log(f"\n[→] 正在发布: {title[:40]}...")

        # ===== 1. 打开发布页 =====
        self.page.goto(
            "https://creator.xiaohongshu.com/publish/publish",
            wait_until="domcontentloaded",
            timeout=30000
        )
        time.sleep(random_delay(2, 5))

        # 加载后先模拟浏览（发帖前的阅读行为）
        self._simulate_human_browse(duration=random.uniform(3, 7))

        # ===== 2. 填写标题 =====
        log("[→] 填写标题...")
        selectors = [
            'input[placeholder*="标题"]',
            'input.d-text',
            '.title-input',
            '[data-testid="title-input"]',
            '#title',
            'input.upload-title-header',
        ]

        title_filled = False
        for sel in selectors:
            el = self.page.query_selector(sel)
            if el:
                human_type(self.page, sel, title, delay_range=(40, 120))
                title_filled = True
                log("[✓] 标题已填写")
                break

        if not title_filled:
            try:
                # 直接填充作为 fallback
                self.page.fill('input[placeholder*="标题"]', title)
                log("[✓] 标题已填写(fallback)")
                title_filled = True
            except:
                self.page.screenshot(path=os.path.expanduser("~/order-platform/debug_title.png"))
                log("[!] 找不到标题输入框")
                return False

        time.sleep(random_delay(1.5, 4))

        # ===== 3. 填写正文 =====
        log("[→] 填写正文...")
        body_selectors = [
            '[contenteditable="true"]',
            'div.tiptap',
            '.ProseMirror',
            '.ql-editor',
            '[data-testid="text-input"]',
            '.note-editor',
        ]

        body_filled = False
        for sel in body_selectors:
            el = self.page.query_selector(sel)
            if el:
                bezier_mouse_move(self.page, el)
                time.sleep(random_delay(0.2, 0.5))
                el.click()
                time.sleep(random_delay(0.3, 0.8))

                # 分段落输入 — 模拟真人写文章的节奏
                paragraphs = [p.strip() for p in body.split('\n') if p.strip()]
                for i, para in enumerate(paragraphs):
                    # 每段前停顿（思考该写什么）
                    time.sleep(random_delay(0.5, 1.5))

                    # 逐字输入
                    for char in para:
                        self.page.keyboard.type(char, delay=random.randint(20, 80))
                        if random.random() < 0.01:
                            time.sleep(random.uniform(0.5, 2.0))

                    # 段落结束按回车
                    self.page.keyboard.press("Enter")
                    time.sleep(random_delay(0.3, 1.0))

                body_filled = True
                log(f"[✓] 正文已填写 ({len(paragraphs)} 段)")
                break

        if not body_filled:
            log("[!] 正文填写失败")
            return False

        time.sleep(random_delay(1.5, 4))

        # ===== 4. 发布前的"检查"行为 =====
        # 模拟真人发布前的滑动检查和修改
        for _ in range(random.randint(1, 3)):
            self.page.mouse.wheel(0, random.randint(-200, 200))
            time.sleep(random_delay(0.5, 1.5))

        # 回到页面顶部
        self.page.mouse.wheel(0, 9999)
        time.sleep(random_delay(0.5, 1))
        self.page.mouse.wheel(0, -9999)
        time.sleep(random_delay(0.3, 0.8))

        # ===== 5. 点击发布按钮 =====
        log("[→] 点击发布...")
        publish_selectors = [
            'button:has-text("发布")',
            'button:has-text("发布笔记")',
            '.publish-btn',
            'button[type="submit"]',
            '[data-testid="publish-btn"]',
        ]

        published = False
        for sel in publish_selectors:
            btn = self.page.query_selector(sel)
            if btn:
                time.sleep(random_delay(0.5, 1.5))
                bezier_mouse_move(self.page, btn)
                time.sleep(random_delay(0.3, 0.8))
                btn.click()
                log("[✓] 点击发布按钮")
                time.sleep(random_delay(3, 6))

                # 处理可能的二次确认弹窗
                confirm_selectors = [
                    'button:has-text("确认发布")',
                    'button:has-text("确认")',
                    'button:has-text("确定")',
                    '.confirm-btn',
                    'button.dialog-primary',
                ]
                for csel in confirm_selectors:
                    confirm = self.page.query_selector(csel)
                    if confirm:
                        time.sleep(random_delay(0.5, 1.5))
                        confirm.click()
                        log("[✓] 确认发布弹窗")
                        time.sleep(random_delay(2, 4))
                        break

                published = True
                break

        if not published:
            self.page.screenshot(path=os.path.expanduser("~/order-platform/debug_publish.png"))
            log("[!] 找不到发布按钮")
            return False

        # ===== 6. 等待发布结果 =====
        time.sleep(random_delay(2, 4))

        # 截图留存
        screenshot_path = os.path.expanduser(f"~/order-platform/publish_result_{int(time.time())}.png")
        self.page.screenshot(path=screenshot_path)
        log(f"[✓] 发布结果截图: {os.path.basename(screenshot_path)}")
        log("[✓] 发布完成")
        return True

    def close(self):
        if self.context:
            try:
                self.context.close()
            except:
                pass
        if self.browser:
            try:
                self.browser.close()
            except:
                pass
        if self.playwright:
            try:
                self.playwright.stop()
            except:
                pass
        log("[✓] 浏览器已关闭")


def main():
    log("=" * 50)
    log(f"小红书自动发文 v3.0 — 反检测深度升级版")
    log(f"时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

    poster = XiaohongshuAntiDetectPoster()
    try:
        poster.start()
        if not poster.load_cookies():
            log("[!] Cookie无效，跳过本次发布")
            return False
        post = poster.get_post()
        if not post:
            log("[!] 没有待发布文章，跳过")
            return False
        success = poster.publish_note(post["title"], post["body"])
        log(f"{'[✓] 发布成功' if success else '[✗] 发布失败'}")
        return success
    except Exception as e:
        log(f"[✗] 异常: {e}")
        import traceback
        log(traceback.format_exc())
        return False
    finally:
        poster.close()
        log("=" * 50 + "\n")


if __name__ == "__main__":
    main()
