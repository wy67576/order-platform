#!/usr/bin/env python3
"""小红书自动发笔记 - 更新版选择器"""
import json, time, os, sys, argparse
from pathlib import Path
from playwright.sync_api import sync_playwright

BASE_DIR = Path(__file__).parent
COOKIE_FILE = BASE_DIR / "xhs_cookies.json"

def publish(title, text, image_path=None):
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=["--no-sandbox"])
        context = browser.new_context(viewport={"width": 1280, "height": 900})
        with open(COOKIE_FILE) as f:
            context.add_cookies(json.load(f))
        page = context.new_page()

        print("[1/5] 打开发布页...")
        page.goto("https://creator.xiaohongshu.com/publish/publish?from=homepage&target=image&openFilePicker=true", timeout=30000)
        time.sleep(4)

        if "login" in page.url:
            print("  ❌ 被重定向到登录页，cookie可能过期")
            browser.close()
            return False

        if image_path and os.path.isfile(image_path):
            print("[2/5] 上传图片...")
            # Try old selector first, then fallback
            fi = page.query_selector("input.upload-input")
            if not fi:
                fi = page.query_selector("input[type='file']")
            if fi:
                fi.evaluate("el => el.style.display = 'block'")
                time.sleep(0.5)
                fi.set_input_files(image_path)
                time.sleep(5)
                print("  ✅ 图片已上传")
            else:
                print("  ⚠️ 找不到文件输入框")
        else:
            print("[2/5] 跳过图片上传（纯文字笔记）")

        print("[3/5] 填写标题和正文...")
        # Title - try multiple selectors
        title_input = page.query_selector("INPUT.d-text")
        if not title_input:
            title_input = page.evaluate("""(t) => {
                const inp = document.querySelector('input:not([type="file"]):not([type="hidden"])');
                if (inp) { inp.focus(); 
                    const d = Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, 'value');
                    if (d?.set) d.set.call(inp, t); else inp.value = t;
                    inp.dispatchEvent(new Event('input', {bubbles: true}));
                    inp.dispatchEvent(new Event('change', {bubbles: true}));
                    return 'filled';
                }
                return 'no input';
            }""", title)
            print(f"  Title: {title_input}")
        else:
            title_input.fill(title)
            time.sleep(0.5)
            print("  ✅ 标题已填")

        # Text
        editor = page.query_selector("DIV.tiptap.ProseMirror")
        if editor:
            editor.click()
            time.sleep(0.5)
            page.keyboard.type(text, delay=20)
            print("  ✅ 正文已填（键盘输入）")
        else:
            result = page.evaluate("""(c) => {
                for (const ed of document.querySelectorAll('[contenteditable="true"]')) {
                    if (ed.offsetParent !== null) {
                        ed.focus(); ed.innerText = c;
                        ed.dispatchEvent(new Event('input', {bubbles: true}));
                        return 'filled';
                    }
                }
                return 'no editor';
            }""", text)
            print(f"  Text: {result}")

        print("[4/5] 发布...")
        time.sleep(1)
        # Try multiple publish button selectors
        publish_btn = page.query_selector("BUTTON:has-text('发布')")
        if not publish_btn:
            publish_btn = page.query_selector("xhs-publish-btn")
        if publish_btn:
            publish_btn.click()
            print("  ✅ 已点击发布")
            time.sleep(8)
        else:
            # Try JS click
            clicked = page.evaluate("""() => {
                const btn = document.querySelector('xhs-publish-btn');
                if (btn) { btn.click(); return 'clicked'; }
                return 'not found';
            }""")
            print(f"  Publish JS: {clicked}")
            time.sleep(5)

        print("[5/5] 检查结果...")
        screenshot = BASE_DIR / f"publish_{int(time.time())}.png"
        page.screenshot(path=str(screenshot))

        success = "success" in page.url or "发布成功" in page.content()
        if success:
            print(f"✅ 发布成功！截图: {screenshot.name}")
        else:
            print(f"⚠️ 可能失败, URL: {page.url.split('?')[0]}")
            print(f"   截图: {screenshot.name}")

        browser.close()
        return success

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="小红书自动发笔记")
    parser.add_argument("--title", help="笔记标题")
    parser.add_argument("--text", help="笔记正文")
    parser.add_argument("--image", help="图片路径")
    args = parser.parse_args()
    if args.title and args.text:
        publish(args.title, args.text, args.image)
    else:
        print("用法: python3 publish_note.py --title \"标题\" --text \"正文\" [--image 图片路径]")
