"""
全自动Chrome安装脚本
aria2下载完成后自动解压配置给Playwright使用
自包含，不依赖系统命令
"""
import zipfile
import os
import sys
import shutil

CHROME_ZIP = "/home/yxy/downloads/chrome-linux64.zip"
CHROME_DIR = "/home/yxy/downloads/chrome-linux64"
PLAYWRIGHT_CACHE = os.path.expanduser("~/.cache/ms-playwright")
TARGET_DIR = os.path.join(PLAYWRIGHT_CACHE, "chromium-1217", "chrome-linux64")

def check_download():
    """检查下载完整性"""
    if not os.path.exists(CHROME_ZIP):
        print(f"[✗] 文件不存在: {CHROME_ZIP}")
        return False
    
    size = os.path.getsize(CHROME_ZIP)
    print(f"[i] 压缩包大小: {size/1024/1024:.1f} MB (应为 ~170MB)")
    
    if size < 170 * 1024 * 1024:
        print("[✗] 文件不完整，请等待下载完成")
        return False
    
    print("[✓] 文件大小正常")
    return True

def verify_zip():
    """验证zip文件完整性"""
    try:
        with zipfile.ZipFile(CHROME_ZIP) as z:
            # 测试所有文件
            bad = z.testzip()
            if bad:
                print(f"[✗] ZIP损坏: {bad}")
                return False
            print(f"[✓] ZIP文件完整，包含 {len(z.namelist())} 个文件")
            for f in z.namelist()[:5]:
                print(f"  - {f}")
            return True
    except Exception as e:
        print(f"[✗] ZIP验证失败: {e}")
        return False

def extract_chrome():
    """解压Chrome"""
    os.makedirs(CHROME_DIR, exist_ok=True)
    
    print(f"[i] 正在解压到 {CHROME_DIR} ...")
    with zipfile.ZipFile(CHROME_ZIP) as z:
        z.extractall(CHROME_DIR)
    
    # 验证chrome二进制是否存在
    chrome_bin = os.path.join(CHROME_DIR, "chrome-linux64", "chrome")
    if os.path.exists(chrome_bin):
        os.chmod(chrome_bin, 0o755)
        print(f"[✓] Chrome二进制: {chrome_bin}")
        return True
    else:
        # 可能是直接解压到根目录
        for root, dirs, files in os.walk(CHROME_DIR):
            for f in files:
                if f == "chrome":
                    full = os.path.join(root, f)
                    os.chmod(full, 0o755)
                    print(f"[✓] 找到Chrome: {full}")
                    return True
        print("[✗] 找不到chrome二进制")
        return False

def copy_to_playwright():
    """复制到Playwright缓存目录"""
    src = os.path.join(CHROME_DIR, "chrome-linux64")
    if not os.path.exists(src):
        # 尝试找
        for root, dirs, files in os.walk(CHROME_DIR):
            for d in dirs:
                if 'chrome' in d.lower():
                    src = os.path.join(root, d)
                    break
    
    if not os.path.exists(src):
        print("[✗] 找不到chrome目录")
        return False
    
    os.makedirs(TARGET_DIR, exist_ok=True)
    print(f"[i] 复制到 {TARGET_DIR} ...")
    
    for item in os.listdir(src):
        s = os.path.join(src, item)
        d = os.path.join(TARGET_DIR, item)
        if os.path.isdir(s):
            shutil.copytree(s, d, dirs_exist_ok=True)
        else:
            shutil.copy2(s, d)
    
    print(f"[✓] 复制完成到Playwright缓存")
    return True

def test_playwright():
    """测试Playwright能否用这个Chrome"""
    print("\n[i] 测试Playwright...")
    try:
        from playwright.sync_api import sync_playwright
        
        chrome_path = os.path.join(TARGET_DIR, "chrome")
        if not os.path.exists(chrome_path):
            chrome_path = "/home/yxy/downloads/chrome-linux64/chrome-linux64/chrome"
        
        with sync_playwright() as p:
            browser = p.chromium.launch(
                executable_path=chrome_path,
                headless=True,
                args=["--no-sandbox", "--disable-gpu"]
            )
            page = browser.new_page()
            page.goto("https://www.baidu.com")
            title = page.title()
            browser.close()
            print(f"[✓] Chrome工作正常! 百度标题: {title}")
            return True
    except Exception as e:
        print(f"[✗] Playwright测试失败: {e}")
        return False

def main():
    print("=" * 50)
    print("Chrome全自动安装脚本 v1.0")
    print("=" * 50)
    
    if not check_download():
        sys.exit(1)
    
    if not verify_zip():
        sys.exit(1)
    
    if not extract_chrome():
        sys.exit(1)
    
    if not copy_to_playwright():
        sys.exit(1)
    
    test_playwright()
    
    print("\n" + "=" * 50)
    print("安装完成!")

if __name__ == "__main__":
    main()
