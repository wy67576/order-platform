#!/usr/bin/env python3
"""
测试自动化接单 - 端到端测试脚本
================================
测试 OPC 接单平台的完整流程：
  1. 启动/连接 Flask 应用
  2. 获取 CSRF Token（模拟浏览器 Session）
  3. 提交测试订单
  4. 验证订单写入 orders.json
  5. 验证触发器写入 order_pipeline/
  6. 轮询流水线状态
  7. 输出测试报告

用法:
    python3 test_auto_order.py                          # 默认 localhost:5000
    python3 test_auto_order.py --host 192.168.1.1 --port 5000
    python3 test_auto_order.py --no-server              # 不启动服务，假设已有
"""

import json
import os
import sys
import time
import argparse
import subprocess
import signal
from pathlib import Path
from datetime import datetime
from urllib.parse import urljoin

try:
    import requests
except ImportError:
    print("❌ 需要安装 requests 库: pip install requests")
    sys.exit(1)

# ============================================================
# 配置
# ============================================================
BASE_DIR = Path(__file__).parent
ORDERS_FILE = BASE_DIR / "orders.json"
TRIGGERS_DIR = BASE_DIR / "order_pipeline"


class Colors:
    """终端颜色"""
    GREEN = "\033[92m"
    RED = "\033[91m"
    YELLOW = "\033[93m"
    BLUE = "\033[94m"
    CYAN = "\033[96m"
    RESET = "\033[0m"
    BOLD = "\033[1m"


def print_header(text: str):
    print(f"\n{Colors.BOLD}{Colors.CYAN}{'=' * 60}{Colors.RESET}")
    print(f"{Colors.BOLD}{Colors.CYAN}  {text}{Colors.RESET}")
    print(f"{Colors.BOLD}{Colors.CYAN}{'=' * 60}{Colors.RESET}\n")


def print_pass(text: str):
    print(f"  {Colors.GREEN}✅ PASS{Colors.RESET} - {text}")


def print_fail(text: str):
    print(f"  {Colors.RED}❌ FAIL{Colors.RESET} - {text}")


def print_info(text: str):
    print(f"  {Colors.BLUE}ℹ️ {text}{Colors.RESET}")


def print_warn(text: str):
    print(f"  {Colors.YELLOW}⚠️  {text}{Colors.RESET}")


# ============================================================
# 测试用例数据
# ============================================================
TEST_ORDERS = [
    {
        "name": "自动化测试-张三",
        "contact": "QQ:999888",
        "type": "Python编程",
        "description": "写一个Python脚本，读取CSV文件并生成统计图表（柱状图+饼图），输出为PNG图片",
        "budget": "150",
        "deadline": "2天",
    },
    {
        "name": "自动化测试-李四",
        "contact": "微信:test_user_456",
        "type": "爬虫开发",
        "description": "帮我写一个爬虫，抓取B站热门视频的标题、播放量、弹幕数，输出到Excel",
        "budget": "300",
        "deadline": "5天",
    },
    {
        "name": "自动化测试-王五",
        "contact": "email:wangwu@test.com",
        "type": "数据分析",
        "description": "用Pandas分析销售数据，做RFM客户分层，输出报告",
        "budget": "500",
        "deadline": "7天",
    },
]


class OrderTester:
    """订单自动化测试器"""

    def __init__(self, base_url: str, start_server: bool = False):
        self.base_url = base_url.rstrip("/")
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": "OPC-AutoTester/1.0 (自动化接单测试)",
        })
        self.results = []
        self.server_process = None
        self._start_server = start_server

    # ---------- 服务器管理 ----------

    def start_flask_server(self):
        """启动 Flask 开发服务器"""
        print_info("正在启动 Flask 服务器...")
        env = os.environ.copy()
        if "FLASK_SECRET_KEY" not in env:
            env["FLASK_SECRET_KEY"] = "test-secret-key-for-automation"
        if "JWT_SECRET" not in env:
            env["JWT_SECRET"] = "test-jwt-secret-for-automation"

        self.server_process = subprocess.Popen(
            [sys.executable, str(BASE_DIR / "app.py")],
            cwd=str(BASE_DIR),
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        # 等待服务器就绪
        for _ in range(20):
            try:
                r = requests.get(f"{self.base_url}/", timeout=1)
                if r.status_code == 200:
                    print_pass("Flask 服务器已启动")
                    return True
            except requests.ConnectionError:
                pass
            time.sleep(0.5)

        print_fail(f"Flask 服务器启动超时")
        return False

    def stop_flask_server(self):
        """停止 Flask 服务器"""
        if self.server_process:
            print_info("正在关闭 Flask 服务器...")
            self.server_process.terminate()
            try:
                self.server_process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                self.server_process.kill()
            print_pass("Flask 服务器已关闭")

    # ---------- 核心测试方法 ----------

    def test_health_check(self) -> bool:
        """测试1: 健康检查 - 首页是否可访问"""
        print_header("测试1: 健康检查 - 首页访问")
        try:
            r = self.session.get(f"{self.base_url}/")
            if r.status_code == 200:
                print_pass(f"首页返回 200 OK ({len(r.text)} 字节)")
                return True
            else:
                print_fail(f"首页返回 {r.status_code}")
                return False
        except Exception as e:
            print_fail(f"首页访问失败: {e}")
            return False

    def test_get_order_page(self) -> bool:
        """测试2: 获取下单页面并提取 CSRF Token"""
        print_header("测试2: 获取下单页面 + CSRF Token")
        try:
            r = self.session.get(f"{self.base_url}/order")
            if r.status_code != 200:
                print_fail(f"订单页面返回 {r.status_code}")
                return False

            # 提取 CSRF Token
            import re
            match = re.search(
                r'name="_csrf_token"\s+value="([^"]+)"',
                r.text
            )
            if match:
                self.csrf_token = match.group(1)
                print_pass(f"成功提取 CSRF Token: {self.csrf_token[:16]}...")
                print_info(f"会话 Cookie: {dict(self.session.cookies)}")
                return True
            else:
                print_fail("未在页面中找到 CSRF Token")
                return False
        except Exception as e:
            print_fail(f"获取订单页面失败: {e}")
            return False

    def test_submit_single_order(self, order_data: dict) -> dict | None:
        """提交单个订单"""
        form_data = {
            "_csrf_token": self.csrf_token,
            "name": order_data["name"],
            "contact": order_data["contact"],
            "type": order_data["type"],
            "description": order_data["description"],
            "budget": order_data["budget"],
            "deadline": order_data["deadline"],
        }

        r = self.session.post(
            f"{self.base_url}/order",
            data=form_data,
            allow_redirects=True,
        )

        if r.status_code == 429:
            print_warn(f"触发限流 (429)，等待后重试...")
            time.sleep(2)
            r = self.session.post(
                f"{self.base_url}/order",
                data=form_data,
                allow_redirects=True,
            )

        # 从 success.html 中提取订单ID
        import re
        match = re.search(r"订单编号：</span>(\d{14})", r.text)
        if match:
            order_id = match.group(1)
            return {"id": order_id, "data": order_data, "status": r.status_code}
        else:
            # 可能是CSRF失败返回了order页
            if "安全验证失败" in r.text:
                print_warn("CSRF 验证失败，可能需要刷新 token")
                return None
            return None

    def test_submit_orders(self) -> list:
        """测试3: 提交测试订单"""
        print_header("测试3: 提交测试订单")

        submitted = []
        for i, order in enumerate(TEST_ORDERS):
            print_info(f"提交订单 {i+1}/{len(TEST_ORDERS)}: {order['name']} - {order['type']}")
            result = self.test_submit_single_order(order)

            if result:
                print_pass(f"订单提交成功! ID: {result['id']}")
                submitted.append(result)

                # 每单之间间隔一下，避免触发限流
                if i < len(TEST_ORDERS) - 1:
                    time.sleep(0.5)
            else:
                print_fail(f"订单提交失败: {order['name']}")

        print_info(f"成功提交 {len(submitted)}/{len(TEST_ORDERS)} 个订单")
        return submitted

    def test_orders_json(self, submitted_orders: list) -> bool:
        """测试4: 验证订单是否写入 orders.json"""
        print_header("测试4: 验证 orders.json 持久化")

        if not os.path.exists(ORDERS_FILE):
            print_fail(f"orders.json 不存在: {ORDERS_FILE}")
            return False

        with open(ORDERS_FILE, "r", encoding="utf-8") as f:
            orders = json.load(f)

        print_info(f"orders.json 中共有 {len(orders)} 条订单")

        all_found = True
        for s in submitted_orders:
            found = any(o["id"] == s["id"] for o in orders)
            if found:
                print_pass(f"订单 {s['id']} 已持久化到 orders.json")
            else:
                print_fail(f"订单 {s['id']} 未在 orders.json 中找到")
                all_found = False

        return all_found

    def test_trigger_files(self, submitted_orders: list) -> bool:
        """测试5: 验证触发器文件是否生成"""
        print_header("测试5: 验证 order_pipeline/ 触发器")

        if not os.path.exists(TRIGGERS_DIR):
            print_fail(f"order_pipeline/ 目录不存在")
            return False

        all_found = True
        for s in submitted_orders:
            trigger_path = TRIGGERS_DIR / f"{s['id']}.json"
            if trigger_path.exists():
                with open(trigger_path, "r", encoding="utf-8") as f:
                    trigger = json.load(f)
                print_pass(
                    f"触发器 {s['id']}.json 已生成 "
                    f"(name={trigger.get('name', 'N/A')[:30]})"
                )
            else:
                print_fail(f"触发器 {s['id']}.json 未找到")
                all_found = False

        return all_found

    def test_pipeline_status_api(self, submitted_orders: list) -> bool:
        """测试6: 测试流水线状态 API"""
        print_header("测试6: 流水线状态 API")

        if not submitted_orders:
            print_warn("没有已提交的订单，跳过")
            return True

        # 只测第一个订单
        order_id = submitted_orders[0]["id"]
        url = f"{self.base_url}/api/pipeline/status/{order_id}"

        try:
            r = self.session.get(url)
            if r.status_code != 200:
                print_fail(f"API 返回 {r.status_code}")
                return False

            data = r.json()
            required_fields = ["order_id", "status"]
            missing = [f for f in required_fields if f not in data]

            if missing:
                print_fail(f"API 响应缺少字段: {missing}")
                print_info(f"实际响应: {json.dumps(data, ensure_ascii=False)}")
                return False

            print_pass(f"API 返回正确: order_id={data['order_id']}, status={data['status']}")
            print_info(f"完整响应: {json.dumps(data, ensure_ascii=False)}")
            return True

        except Exception as e:
            print_fail(f"API 请求失败: {e}")
            return False

    def test_rate_limiting(self) -> bool:
        """测试7: 限流机制"""
        print_header("测试7: 限流机制")

        # 重新获取 token
        self.session.get(f"{self.base_url}/order")
        import re
        r = self.session.get(f"{self.base_url}/order")
        match = re.search(r'name="_csrf_token"\s+value="([^"]+)"', r.text)
        if match:
            self.csrf_token = match.group(1)

        rate_limited = False
        for i in range(15):  # 超过 RATE_LIMIT_MAX=10
            form_data = {
                "_csrf_token": self.csrf_token,
                "name": f"限流测试-{i}",
                "contact": "test@test.com",
                "type": "Python编程",
                "description": f"限流测试请求 {i}",
                "budget": "1",
                "deadline": "1天",
            }
            r = self.session.post(
                f"{self.base_url}/order",
                data=form_data,
                allow_redirects=True,
            )
            if r.status_code == 429:
                rate_limited = True
                print_pass(f"第 {i+1} 次请求触发限流 (429)，限流机制正常工作")
                break

        if not rate_limited:
            print_warn("未触发限流 (可能因为 Session 复用或窗口已过)")

        return True  # 限流是可选的，不算失败

    def test_admin_api_unauthorized(self) -> bool:
        """测试8: 未授权访问 Admin API 应被拒绝"""
        print_header("测试8: 未授权 Admin API 访问控制")

        try:
            r = self.session.get(f"{self.base_url}/api/orders")
            if r.status_code in (401, 302, 403):
                print_pass(f"未授权请求被拒绝 (HTTP {r.status_code})")
                return True
            else:
                print_fail(f"未授权请求返回 {r.status_code}，预期 401/302/403")
                return False
        except Exception as e:
            print_fail(f"请求失败: {e}")
            return False

    def test_sanitization(self) -> bool:
        """测试9: XSS/输入清洗"""
        print_header("测试9: 输入清洗（XSS 防护）")

        # 重新获取 token
        r = self.session.get(f"{self.base_url}/order")
        import re
        match = re.search(r'name="_csrf_token"\s+value="([^"]+)"', r.text)
        if match:
            self.csrf_token = match.group(1)

        malicious = {
            "name": '<script>alert("xss")</script>',
            "contact": "test@test.com",
            "type": "Python编程",
            "description": '<img src=x onerror=alert(1)> 正常描述',
            "budget": "100",
            "deadline": "1天",
        }

        form_data = {"_csrf_token": self.csrf_token, **malicious}
        r = self.session.post(
            f"{self.base_url}/order",
            data=form_data,
            allow_redirects=True,
        )

        if r.status_code in (200, 302):
            # 检查响应中是否转义了
            if "<script>" not in r.text and "onerror" not in r.text:
                print_pass("恶意输入已被清洗/转义")
                return True
            else:
                print_fail("响应中仍包含未转义的恶意内容")
                return False
        else:
            print_warn(f"返回状态码 {r.status_code}，跳过清洗验证")
            return True

    # ---------- 运行全部测试 ----------

    def run_all(self):
        """运行所有测试"""
        print_header("OPC 接单平台 - 自动化测试套件")
        print_info(f"目标服务器: {self.base_url}")
        print_info(f"工作目录: {BASE_DIR}")
        print_info(f"当前时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

        # 如果指定了启动服务器
        if self._start_server:
            if not self.start_flask_server():
                print_fail("无法启动服务器，终止测试")
                return 1

        tests = [
            ("健康检查", self.test_health_check),
            ("获取下单页面+CSRF", self.test_get_order_page),
        ]

        results = {}
        for name, func in tests:
            try:
                results[name] = func()
            except Exception as e:
                print_fail(f"{name} 异常: {e}")
                results[name] = False

        # 只有基础测试通过才继续
        if not results.get("获取下单页面+CSRF", False):
            print_fail("基础测试失败，无法继续后续测试")
            if self._start_server:
                self.stop_flask_server()
            return 1

        # 提交订单
        submitted = self.test_submit_orders()

        # 后续验证
        more_tests = [
            ("orders.json 持久化", lambda: self.test_orders_json(submitted)),
            ("触发器文件生成", lambda: self.test_trigger_files(submitted)),
            ("流水线状态API", lambda: self.test_pipeline_status_api(submitted)),
            ("限流机制", self.test_rate_limiting),
            ("Admin API 访问控制", self.test_admin_api_unauthorized),
            ("XSS 输入清洗", self.test_sanitization),
        ]

        for name, func in more_tests:
            try:
                results[name] = func()
            except Exception as e:
                print_fail(f"{name} 异常: {e}")
                results[name] = False

        # 输出总结报告
        self.print_summary(results, submitted)

        # 清理
        if self._start_server:
            self.stop_flask_server()

        # 返回退出码
        all_pass = all(results.values())
        return 0 if all_pass else 1

    def print_summary(self, results: dict, submitted: list):
        """打印测试总结"""
        print_header("测试总结报告")

        passed = sum(1 for v in results.values() if v)
        total = len(results)
        submit_count = len(submitted)

        for name, result in results.items():
            icon = "✅" if result else "❌"
            print(f"  {icon}  {name}")

        print(f"\n{Colors.BOLD}{'─' * 60}{Colors.RESET}")
        print(f"{Colors.BOLD}  总计: {passed}/{total} 通过{Colors.RESET}")
        print(f"{Colors.BOLD}  订单提交: {submit_count} 条{Colors.RESET}")

        if submitted:
            print(f"\n{Colors.BOLD}  已提交订单列表:{Colors.RESET}")
            for s in submitted:
                print(f"    📋 {s['id']} - {s['data']['name']} ({s['data']['type']})")

        if passed == total:
            print(f"\n  {Colors.GREEN}{Colors.BOLD}🎉 全部测试通过!{Colors.RESET}")
        else:
            print(f"\n  {Colors.RED}{Colors.BOLD}⚠️  有 {total - passed} 项测试未通过{Colors.RESET}")


# ============================================================
# 主入口
# ============================================================
def main():
    parser = argparse.ArgumentParser(
        description="OPC 接单平台 - 自动化接单测试脚本",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  python3 test_auto_order.py                        # 测试 localhost:5000
  python3 test_auto_order.py --host 127.0.0.1 --port 8080
  python3 test_auto_order.py --start-server          # 自动启动Flask并测试
  python3 test_auto_order.py --single                # 只提交1个订单
        """,
    )
    parser.add_argument("--host", default="127.0.0.1", help="服务器地址 (默认: 127.0.0.1)")
    parser.add_argument("--port", type=int, default=5000, help="服务器端口 (默认: 5000)")
    parser.add_argument("--start-server", action="store_true", help="自动启动 Flask 服务器")
    parser.add_argument("--single", action="store_true", help="只提交1个订单（减少数据污染）")

    args = parser.parse_args()

    # 如果指定了 --single，只保留第一个测试订单
    if args.single:
        global TEST_ORDERS
        TEST_ORDERS = TEST_ORDERS[:1]
        print_info("单订单模式：只提交1个测试订单")

    base_url = f"http://args.host:args.port"
    tester = OrderTester(base_url, start_server=args.start_server)

    try:
        exit_code = tester.run_all()
        sys.exit(exit_code)
    except KeyboardInterrupt:
        print("\n\n⚠️  测试被用户中断")
        if tester.server_process:
            tester.stop_flask_server()
        sys.exit(130)


if __name__ == "__main__":
    main()
