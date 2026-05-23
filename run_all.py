"""
主入口：全自动小红书发文流程
1. 等待Chrome下载完成
2. 自动解压安装
3. 登录小红书发布文章
"""
import subprocess
import time
import os
import sys

def wait_for_download():
    """等待Chrome下载完成"""
    zip_path = "/home/yxy/downloads/chrome-linux64.zip"
    target_size = 170 * 1024 * 1024  # 170MB
    
    print("[i] 等待Chrome下载完成...")
    while True:
        if os.path.exists(zip_path):
            size = os.path.getsize(zip_path)
            pct = size / target_size * 100
            print(f"  进度: {size/1024/1024:.1f}MB / 170MB ({pct:.0f}%)", end="\r")
            if size >= target_size:
                print(f"\n[✓] 下载完成!")
                return True
        time.sleep(30)


def install_chrome():
    """安装Chrome"""
    print("\n[i] 正在解压安装Chrome...")
    result = subprocess.run(
        [sys.executable, "/home/yxy/order-platform/auto_install_chrome.py"],
        capture_output=True, text=True
    )
    print(result.stdout)
    if result.returncode != 0:
        print(f"[✗] 安装失败: {result.stderr}")
        return False
    return True


def publish_posts():
    """发布文章"""
    print("\n[i] 开始发布文章...")
    result = subprocess.run(
        [sys.executable, "/home/yxy/order-platform/xiaohongshu_auto_poster.py"],
        capture_output=True, text=True
    )
    print(result.stdout)
    if result.returncode != 0:
        print(f"[✗] 发布失败: {result.stderr}")
        return False
    return True


def main():
    print("=" * 50)
    print("全自动小红书发文系统 v1.0")
    print("=" * 50)
    
    # 1. 等下载
    if not wait_for_download():
        return
    
    # 2. 安装
    if not install_chrome():
        return
    
    # 3. 发布
    publish_posts()
    
    print("\n[✓] 全流程完成!")


if __name__ == "__main__":
    main()
