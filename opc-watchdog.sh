#!/bin/bash
# OPC 自动启动看门狗 — 在WSL启动时自动拉起Flask+Cloudflare Tunnel
# 每60秒检查一次，进程挂了自动重启

FLASK_DIR="$HOME/order-platform"
FLASK_PIDFILE="/tmp/opc_flask.pid"
TUNNEL_PIDFILE="/tmp/opc_tunnel.pid"
LOG="/tmp/opc_watchdog.log"
TUNNEL_LOG="/tmp/cloudflared.log"

log() {
    echo "[$(date '+%H:%M:%S')] $1" >> "$LOG"
}

while true; do
    # ====== Flask ======
    if [ -f "$FLASK_PIDFILE" ]; then
        FPID=$(cat "$FLASK_PIDFILE")
        if ! kill -0 "$FPID" 2>/dev/null; then
            log "Flask进程已死，重启..."
            rm -f "$FLASK_PIDFILE"
        fi
    fi

    if [ ! -f "$FLASK_PIDFILE" ]; then
        cd "$FLASK_DIR"
        source "$HOME/.bashrc"
        nohup python3 app.py > /dev/null 2>&1 &
        echo $! > "$FLASK_PIDFILE"
        log "Flask已启动 (PID: $(cat $FLASK_PIDFILE))"
    fi

    # ====== Cloudflare Tunnel ======
    if [ -f "$TUNNEL_PIDFILE" ]; then
        TPID=$(cat "$TUNNEL_PIDFILE")
        if ! kill -0 "$TPID" 2>/dev/null; then
            log "Tunnel进程已死，重启..."
            rm -f "$TUNNEL_PIDFILE"
        fi
    fi

    if [ ! -f "$TUNNEL_PIDFILE" ]; then
        # 清理旧metrics端口
        kill $(lsof -ti:20241 2>/dev/null) 2>/dev/null
        nohup cloudflared tunnel --url http://localhost:5000 --no-autoupdate > "$TUNNEL_LOG" 2>&1 &
        echo $! > "$TUNNEL_PIDFILE"
        # 等待Tunnel连接
        sleep 8
        TUNNEL_URL=$(grep -oP 'https://[a-z-]+\.trycloudflare\.com' "$TUNNEL_LOG" | head -1)
        if [ -n "$TUNNEL_URL" ]; then
            log "Tunnel已启动: $TUNNEL_URL (PID: $(cat $TUNNEL_PIDFILE))"
            echo "$TUNNEL_URL" > /tmp/opc_url.txt
        else
            log "Tunnel已启动，等待URL..."
        fi
    fi

    sleep 60
done
