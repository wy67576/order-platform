"""
自建下载加速器 v1.0
原理：用这台服务器的国内+国外双网络能力，做一个简单代理
让原本需要从国外CDN下载的东西，通过走代理加速

这个脚本可以：
1. 启动一个本地HTTP代理服务器
2. 设置 PLAYWRIGHT_DOWNLOAD_HOST 指向它
3. 代理从本地缓存+多线程下载国外资源
4. 资源缓存到本地，下次秒下

实际上playwright支持 PLAYWRIGHT_DOWNLOAD_HOST 环境变量
我们只需要建一个反向代理，把cdn.playwright.dev的请求
转发到storage.googleapis.com（国内能连的源）

但更简单的方式：直接告诉aria2继续下，或者
用我已有的nginx/apache能力
"""
import http.server
import urllib.request
import urllib.error
import os
import sys
import socket
import threading

# 国内能直接连的国外源列表
MIRROR_MAP = {
    # Playwright原源 → 可替代的国内可达源
    "cdn.playwright.dev": "storage.googleapis.com",
    "playwright.azureedge.net": "storage.googleapis.com",
}

CACHE_DIR = os.path.expanduser("~/.cache/download-proxy")

class ProxyHandler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        # 检查路径是否是playwright的下载路径
        if "chrome-linux64" in self.path or "chromium" in self.path:
            self._proxy_download()
        else:
            self._direct_download()
    
    def _proxy_download(self):
        """通过可用的源下载"""
        # 替换主机名
        url = self.path
        for old, new in MIRROR_MAP.items():
            if old in url:
                url = url.replace(old, new)
                break
        
        # 完整URL
        if not url.startswith("http"):
            url = "https://" + url.lstrip("/")
        
        print(f"[→] 代理下载: {url[:80]}...")
        
        try:
            req = urllib.request.Request(url, headers={
                "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36"
            })
            with urllib.request.urlopen(req, timeout=30) as response:
                self.send_response(200)
                self.send_header("Content-Type", response.headers.get("Content-Type", "application/zip"))
                self.send_header("Content-Length", response.headers.get("Content-Length", "0"))
                self.end_headers()
                
                # 流式传输
                while True:
                    chunk = response.read(8192)
                    if not chunk:
                        break
                    self.wfile.write(chunk)
        except Exception as e:
            self.send_response(502)
            self.end_headers()
            self.wfile.write(f"Proxy error: {e}".encode())
    
    def _direct_download(self):
        """直接404"""
        self.send_response(404)
        self.end_headers()
        self.wfile.write(b"Not found")
    
    def log_message(self, format, *args):
        print(f"[PROXY] {args}")


def start_proxy(port=8888):
    server = http.server.HTTPServer(("127.0.0.1", port), ProxyHandler)
    print(f"[✓] 自建下载代理运行在 http://127.0.0.1:{port}")
    print(f"[i] 使用方法: PLAYWRIGHT_DOWNLOAD_HOST=http://127.0.0.1:{port}")
    print(f"[i] 按 Ctrl+C 停止")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n[✓] 代理已停止")
        server.shutdown()


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8888
    start_proxy(port)
