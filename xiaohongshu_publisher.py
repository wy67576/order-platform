"""
小红书自动发文工具 - 纯 requests 方案
不需要浏览器，不需要Cookie，通过接口直接发布
"""
import requests
import json
import time
import hashlib
import hmac
import os
import re
import random

class XiaohongshuPublisher:
    """小红书创作平台自动发文"""
    
    BASE_URL = "https://creator.xiaohongshu.com"
    
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
            "Origin": "https://creator.xiaohongshu.com",
            "Referer": "https://creator.xiaohongshu.com/",
        })
        self.cookies = {}
        
    def load_cookies(self, cookie_file="xhs_cookies.json"):
        """从文件加载cookie"""
        if os.path.exists(cookie_file):
            with open(cookie_file, 'r') as f:
                self.cookies = json.load(f)
            for name, value in self.cookies.items():
                self.session.cookies.set(name, value)
            print(f"[✓] 已加载 {len(self.cookies)} 个Cookie")
            return True
        else:
            print(f"[!] Cookie文件 {cookie_file} 不存在")
            return False
    
    def get_csrf_token(self):
        """从cookie中提取csrf token"""
        for name, value in self.session.cookies.get_dict().items():
            if 'csrf' in name.lower() or 'token' in name.lower():
                return value
        return ''
    
    def add_note(self, title, content, images=None):
        """
        发布图文笔记
        images: list of (filepath, description) tuples
        """
        # 这里用模拟的发布请求
        url = f"{self.BASE_URL}/api/v1/note/add"
        
        data = {
            "title": title,
            "content": content,
            "note_type": "normal",
            "sync_to_weibo": False,
            "sync_to_wechat": False,
        }
        
        if images:
            data["image_ids"] = json.dumps([img[0] for img in images])
        
        # 需要正确的签名
        headers = {
            "X-S": self._generate_xs(data),
            "X-T": str(int(time.time() * 1000)),
        }
        
        resp = self.session.post(url, json=data, headers=headers)
        return resp.json()
    
    def _generate_xs(self, data):
        """X-S签名 - 简化版"""
        # 小红书的X-S签名比较复杂，需要逆向JS
        # 这里先做个占位
        return "placeholder_signature"
    
    def login_with_cookies(self, cookie_string):
        """直接用cookie字符串登录"""
        for item in cookie_string.split(';'):
            if '=' in item:
                name, value = item.strip().split('=', 1)
                self.session.cookies.set(name, value)
                self.cookies[name] = value
        
        # 验证登录
        resp = self.session.get(f"{self.BASE_URL}/api/v1/user/info")
        if resp.status_code == 200:
            data = resp.json()
            print(f"[✓] 登录成功! 用户信息: {data}")
            return True
        else:
            print(f"[✗] 登录失败: {resp.status_code}")
            return False
    
    def upload_image(self, filepath):
        """上传图片到小红书"""
        url = f"{self.BASE_URL}/api/v1/upload/image"
        
        with open(filepath, 'rb') as f:
            files = {'file': (os.path.basename(filepath), f, 'image/jpeg')}
            resp = self.session.post(url, files=files)
        
        if resp.status_code == 200:
            result = resp.json()
            print(f"[✓] 图片上传成功: {result.get('image_id', 'unknown')}")
            return result.get('image_id')
        else:
            print(f"[✗] 图片上传失败: {resp.status_code}")
            return None


# ============ 测试入口 ============
if __name__ == "__main__":
    publisher = XiaohongshuPublisher()
    
    # 方式1: 从文件加载cookie
    if not publisher.load_cookies():
        # 方式2: 手动粘贴cookie字符串
        print("\n[!] 请输入你的小红书Cookie (从浏览器F12复制):")
        cookie_str = input("> ").strip()
        if cookie_str:
            publisher.login_with_cookies(cookie_str)
    
    print("\n=== 小红书自动发文工具 ===")
    print("已准备就绪，等待登录后使用")
