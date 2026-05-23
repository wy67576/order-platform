#!/usr/bin/env python3
"""
XHS 小红书自动发笔记 — Edge CDP 方案
连接 Windows Edge (CDP 端口 14232)，利用已有登录 session 发笔记
避免 Cookie 管理和反爬问题

用法:
  python3 publish_note_cdp.py --title "标题" --text "内容"
  python3 publish_note_cdp.py --title "标题" --text "内容" --image /path/to/img.jpg
  python3 publish_note_cdp.py --title "标题" --text "内容" --image /path/to/img.jpg --cdp-port 14232
"""
import json, time, os, sys, argparse, subprocess, tempfile
from pathlib import Path

BASE_DIR = Path(__file__).parent

def find_edge_cdp(port=14232):
    """Try to find Edge CDP - check WSL->Windows first, then Windows localhost"""
    # WSL can reach Windows host via the default gateway
    import socket
    routes = []
    # Read /proc/net/route to find Windows host IP
    try:
        with open('/proc/net/route') as f:
            for line in f.readlines()[1:]:
                parts = line.strip().split()
                if parts[1] == '00000000' and parts[7] == '00000000':  # default gateway
                    ip_parts = [str(int(parts[2][i:i+2], 16)) for i in range(0, 8, 2)]
                    routes.append('.'.join(reversed(ip_parts)))
    except:
        pass
    # Also try common WSL gateway IPs
    routes.extend(['172.23.80.1', '172.17.0.1', '172.22.64.1', '172.27.64.1'])
    routes = list(dict.fromkeys(routes))  # deduplicate preserving order

    for gw in routes:
        url = f"http://{gw}:{port}/json/version"
        try:
            import urllib.request
            resp = urllib.request.urlopen(url, timeout=2)
            info = json.loads(resp.read())
            ws_url = info.get('webSocketDebuggerUrl', '')
            if ws_url:
                print(f"[CDP] Found Edge at {gw}:{port}")
                print(f"[CDP] Browser: {info.get('Browser', 'unknown')}")
                return gw, ws_url
        except:
            continue
    return None, None

def run_script_on_windows(script_path, title, text, image_path=None, port=14232):
    """Copy script to Windows temp and run via PowerShell"""
    import shutil
    win_dir = r"C:\Users\12561\AppData\Local\Temp\xhs_pub"
    win_script = f"{win_dir}\\publish_note_cdp.py"

    ps_cmd = (
        f'if (!(Test-Path "{win_dir}")) {{ mkdir "{win_dir}" }}; '
        f'Copy-Item "{script_path}" "{win_script}" -Force; '
    )

    if image_path:
        win_img = f"{win_dir}\\{Path(image_path).name}"
        ps_cmd += f'Copy-Item "{image_path}" "{win_img}" -Force; '

    # Escape title/text for PowerShell command line
    safe_title = title.replace('"', '\\"').replace("'", "''")
    safe_text = text.replace('"', '\\"').replace("'", "''")
    ps_cmd += f'python "{win_script}" --title "{safe_title}" --text "{safe_text}" --cdp-port {port}'
    if image_path:
        ps_cmd += f' --image "{win_img}"'

    try:
        result = subprocess.run(
            ["powershell.exe", "-NoP", "-C", ps_cmd],
            capture_output=True, text=True, timeout=180
        )
        for line in result.stdout.split('\n'):
            if line.startswith('XHS_PUBLISH_RESULT='):
                return json.loads(line[len('XHS_PUBLISH_RESULT='):])
        print(f"[Windows stdout] {result.stdout[:500]}")
        if result.stderr:
            print(f"[Windows stderr] {result.stderr[:500]}")
        return {"success": False, "error": "No result marker in output"}
    except subprocess.TimeoutExpired:
        return {"success": False, "error": "Windows script timed out"}
    except Exception as e:
        return {"success": False, "error": str(e)}


def publish_cdp(title, text, image_path=None, cdp_port=14232):
    """
    Core publish function - connect to Edge CDP, upload, fill, publish.
    Can be called from WSL (if CDP accessible) or imported.
    """
    cdp_host = None
    ws_url = None

    # Try to find Edge CDP
    routes_to_try = ['172.23.80.1', '127.0.0.1', '172.17.0.1', '172.22.64.1', '172.27.64.1']
    import urllib.request, socket
    # Read default gateway
    try:
        with open('/proc/net/route') as f:
            for line in f.readlines()[1:]:
                parts = line.strip().split()
                if parts[1] == '00000000' and len(parts) > 7:
                    ip = [str(int(parts[2][i:i+2], 16)) for i in range(0, 8, 2)]
                    routes_to_try.insert(0, '.'.join(reversed(ip)))
    except:
        pass

    routes_to_try = list(dict.fromkeys(routes_to_try))
    for gw in routes_to_try:
        try:
            url = f"http://{gw}:{cdp_port}/json/version"
            resp = urllib.request.urlopen(url, timeout=2)
            info = json.loads(resp.read())
            ws = info.get('webSocketDebuggerUrl', '')
            if ws:
                cdp_host = gw
                ws_url = ws
                print(f"[CDP] Connected to Edge at {gw}:{cdp_port}")
                break
        except:
            continue

    if not ws_url:
        print("[CDP] Edge not found via CDP — will try Windows route")
        return {"success": False, "error": "Edge CDP not found", "need_windows": True}

    # Build CDP WebSocket URL for the publish page target
    # First get list of targets
    try:
        import urllib.request
        list_url = f"http://{cdp_host}:{cdp_port}/json"
        targets = json.loads(urllib.request.urlopen(list_url, timeout=5).read())
        publish_target = None
        for t in targets:
            if 'creator.xiaohongshu.com/publish' in t.get('url', ''):
                publish_target = t
                break
        if not publish_target:
            # Open a new page
            import urllib.request
            open_url = f"http://{cdp_host}:{cdp_port}/json/new?https://creator.xiaohongshu.com/publish/publish"
            resp = urllib.request.urlopen(open_url, timeout=5)
            publish_target = json.loads(resp.read())

        page_ws = publish_target.get('webSocketDebuggerUrl', '')
        if not page_ws:
            return {"success": False, "error": "No page WebSocket URL"}
    except Exception as e:
        return {"success": False, "error": f"Failed to get page target: {e}"}

    # Use Playwright connect_over_cdp
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        try:
            browser = p.chromium.connect_over_cdp(f"http://{cdp_host}:{cdp_port}")
            context = browser.contexts[0] if browser.contexts else browser.new_context()
            pages = context.pages
            page = None
            for pg in pages:
                if 'creator.xiaohongshu.com' in pg.url:
                    page = pg
                    break
            if not page:
                page = context.new_page()
                page.goto("https://creator.xiaohongshu.com/publish/publish", timeout=30000)
                time.sleep(3)

            print(f"[XHS] Current URL: {page.url[:80]}")

            # Upload image
            if image_path and os.path.isfile(image_path):
                print(f"[XHS] Uploading image: {image_path}")
                # Try the upload-input
                upload_btn = page.query_selector("input.upload-input")
                if upload_btn:
                    page.evaluate("document.querySelector('input.upload-input').style.display = 'block'")
                    time.sleep(0.3)
                    upload_btn.set_input_files(image_path)
                    print("[XHS] Image file set, waiting for upload processing...")
                    time.sleep(10)
                else:
                    print("[XHS] No upload-input found, trying file input...")
                    file_input = page.query_selector("input[type=file]")
                    if file_input:
                        file_input.set_input_files(image_path)
                        time.sleep(10)

            # Fill title
            title_input = page.query_selector("input.d-text, input[placeholder*='标题'], .title-input input")
            if title_input:
                title_input.click()
                title_input.fill("")
                time.sleep(0.3)
                page.keyboard.type(title, delay=30)
                print(f"[XHS] Title filled ({len(title)} chars)")
            else:
                print("[XHS] Title input not found, trying JS fill...")
                page.evaluate(f"document.querySelector('input')?.__vue__?.value = '{title.replace(chr(39), '')}'")

            # Fill body
            editor = page.query_selector("div.tiptap.ProseMirror, div[contenteditable=true], .ql-editor")
            if editor:
                editor.click()
                time.sleep(0.5)
                page.keyboard.type(text, delay=15)
                print(f"[XHS] Body filled ({len(text)} chars)")
            else:
                print("[XHS] Editor not found")

            # Click publish
            time.sleep(2)
            publish_btn = page.query_selector("xhs-publish-btn")
            if publish_btn:
                publish_btn.click()
                print("[XHS] Clicked xhs-publish-btn")
            else:
                btn = page.query_selector("button:has-text('发布'), .publish-btn")
                if btn:
                    btn.click()
                    print("[XHS] Clicked publish button")

            time.sleep(5)
            # Check result
            current_url = page.url
            # Take screenshot for confirmation
            ss_path = BASE_DIR / f"xhs_result_{int(time.time())}.png"
            page.screenshot(path=str(ss_path))
            print(f"[XHS] Screenshot saved: {ss_path.name}")

            success = 'publish' not in current_url.lower() or 'success' in current_url.lower()
            browser.close()
            result = {"success": success, "url": current_url, "screenshot": str(ss_path)}
            print(f"XHS_PUBLISH_RESULT={json.dumps(result)}")
            return result

        except Exception as e:
            try: browser.close()
            except: pass
            return {"success": False, "error": str(e)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="XHS CDP Publish")
    parser.add_argument("--title", required=True)
    parser.add_argument("--text", required=True)
    parser.add_argument("--image", default=None)
    parser.add_argument("--cdp-port", type=int, default=14232)
    parser.add_argument("--force-windows", action="store_true",
                        help="Force running on Windows via PowerShell")
    args = parser.parse_args()

    if args.force_windows:
        print("[XHS] Forcing Windows execution...")
        result = run_script_on_windows(__file__, args.title, args.text, args.image, args.cdp_port)
    else:
        result = publish_cdp(args.title, args.text, args.image, args.cdp_port)
        if result.get("need_windows"):
            print("[XHS] Falling back to Windows execution...")
            result = run_script_on_windows(__file__, args.title, args.text, args.image, args.cdp_port)

    status = "✅" if result.get('success') else "❌"
    print(f"\n{status} Result: {json.dumps(result, ensure_ascii=False, default=str)[:300]}")
    sys.exit(0 if result.get('success') else 1)
