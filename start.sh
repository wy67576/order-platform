#!/bin/bash
# OPC接单平台 启动脚本
# 用法: bash ~/order-platform/start.sh

echo "🚀 OPC 平台启动中..."

# 加载环境变量
source ~/.bashrc

# 1. 启动Flask
echo "  [1/2] 启动 Flask..."
cd ~/order-platform
source ~/.bashrc
python3 app.py &
FLASK_PID=$!
sleep 2

# 验证Flask启动
if ! kill -0 $FLASK_PID 2>/dev/null; then
    echo "  ❌ Flask 启动失败"
    exit 1
fi
echo "  ✅ Flask 运行中 (PID: $FLASK_PID)"

# 2. 启动Cloudflare Tunnel
echo "  [2/2] 启动 Cloudflare Tunnel..."
kill $(lsof -ti:20241 2>/dev/null) 2>/dev/null  # 清理旧metrics端口
cloudflared tunnel --url http://localhost:5000 --no-autoupdate > /tmp/cloudflared.log 2>&1 &
CF_PID=$!
sleep 5

# 提取URL
TUNNEL_URL=$(grep -oP 'https://[a-z-]+\.trycloudflare\.com' /tmp/cloudflared.log | head -1)
if [ -n "$TUNNEL_URL" ]; then
    echo "  ✅ Tunnel: $TUNNEL_URL"
else
    echo "  ⚠️  等待Tunnel连接..."
    sleep 5
    TUNNEL_URL=$(grep -oP 'https://[a-z-]+\.trycloudflare\.com' /tmp/cloudflared.log | head -1)
    [ -n "$TUNNEL_URL" ] && echo "  ✅ Tunnel: $TUNNEL_URL" || echo "  ⚠️  Tunnel URL 尚未获取, 查看 /tmp/cloudflared.log"
fi

echo ""
echo "═══════════════════════════════════════════"
echo "  🟢 OPC 平台已上线！"
echo "  ├ 公网: $TUNNEL_URL"
echo "  ├ Admin: $TUNNEL_URL/admin"
echo "  └ 本地: http://localhost:5000"
echo "═══════════════════════════════════════════"
echo ""
echo "如需停止: kill $FLASK_PID $CF_PID"
