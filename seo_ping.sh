#!/bin/bash
# ============================================================
# SEO 搜索引擎 Ping 提交脚本
# 向百度/Google/Bing 提交 sitemap，促进搜索引擎收录
# 建议每天运行一次（文章生成后自动触发）
#
# 用法:
#   bash /home/yxy/order-platform/seo_ping.sh
#   # 或添加到 cron: 0 10 * * * bash /home/yxy/order-platform/seo_ping.sh
# ============================================================

set -euo pipefail

# === 配置 ===
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
LOG_DIR="$SCRIPT_DIR/logs"
LOG_FILE="$LOG_DIR/seo_ping_$(date +%Y%m%d).log"
SITEMAP_PATH="/sitemap.xml"

# 隧道URL文件（由 opc-watchdog.sh 写入）
TUNNEL_URL_FILE="/tmp/opc_url.txt"
CLOUDFLARED_LOG="/tmp/cloudflared.log"

# 超时设置（秒）
CURL_TIMEOUT=30

# === 初始化 ===
mkdir -p "$LOG_DIR"

log() {
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] $1" | tee -a "$LOG_FILE"
}

# === 获取当前网站URL ===
SITE_URL=""

if [ -f "$TUNNEL_URL_FILE" ]; then
    SITE_URL=$(cat "$TUNNEL_URL_FILE" | tr -d '\n' | tr -d ' ')
    if [ -n "$SITE_URL" ]; then
        log "📡 从 $TUNNEL_URL_FILE 读取站点URL: $SITE_URL"
    fi
fi

if [ -z "$SITE_URL" ] && [ -f "$CLOUDFLARED_LOG" ]; then
    SITE_URL=$(grep -oP 'https://[a-z-]+\.trycloudflare\.com' "$CLOUDFLARED_LOG" | tail -1 | tr -d '\n')
    if [ -n "$SITE_URL" ]; then
        log "📡 从 cloudflared 日志提取站点URL: $SITE_URL"
    fi
fi

if [ -z "$SITE_URL" ]; then
    log "❌ 无法获取站点URL，请确保 Cloudflare Tunnel 正在运行"
    log "   期望文件: $TUNNEL_URL_FILE 或 $CLOUDFLARED_LOG"
    exit 1
fi

SITEMAP_URL="${SITE_URL}${SITEMAP_PATH}"

log ""
log "══════════════════════════════════════════════"
log "  🔍 SEO Ping 开始"
log "  站点: $SITE_URL"
log "  Sitemap: $SITEMAP_URL"
log "══════════════════════════════════════════════"

SUCCESS_COUNT=0
TOTAL_COUNT=3

# === 1. 百度 Ping ===
log ""
log "📌 [1/${TOTAL_COUNT}] 提交到 百度 Ping..."
BAIDU_RESP=$(curl -s -o /dev/null -w "%{http_code}" \
    --max-time "$CURL_TIMEOUT" \
    "http://ping.baidu.com/ping?sitemap=${SITEMAP_URL}" 2>/dev/null || echo "000")

if [ "$BAIDU_RESP" = "200" ] || [ "$BAIDU_RESP" = "302" ] || [ "$BAIDU_RESP" = "301" ]; then
    log "  ✅ 百度 Ping 成功 (HTTP $BAIDU_RESP)"
    SUCCESS_COUNT=$((SUCCESS_COUNT + 1))
else
    log "  ⚠️  百度 Ping 返回 HTTP $BAIDU_RESP"
    log "     提示: 国内网络可能需要代理访问百度服务"
fi

# === 2. Google Ping ===
log ""
log "📌 [2/${TOTAL_COUNT}] 提交到 Google Ping..."
GOOGLE_RESP=$(curl -s -o /dev/null -w "%{http_code}" \
    --max-time "$CURL_TIMEOUT" \
    "https://www.google.com/ping?sitemap=${SITEMAP_URL}" 2>/dev/null || echo "000")

if [ "$GOOGLE_RESP" = "200" ] || [ "$GOOGLE_RESP" = "302" ] || [ "$GOOGLE_RESP" = "301" ]; then
    log "  ✅ Google Ping 成功 (HTTP $GOOGLE_RESP)"
    SUCCESS_COUNT=$((SUCCESS_COUNT + 1))
else
    log "  ⚠️  Google Ping 返回 HTTP $GOOGLE_RESP"
    log "     提示: 中国大陆可能无法直接访问 Google 服务"
fi

# === 3. Bing Ping ===
log ""
log "📌 [3/${TOTAL_COUNT}] 提交到 Bing Ping..."
BING_RESP=$(curl -s -o /dev/null -w "%{http_code}" \
    --max-time "$CURL_TIMEOUT" \
    "https://www.bing.com/ping?sitemap=${SITEMAP_URL}" 2>/dev/null || echo "000")

if [ "$BING_RESP" = "200" ] || [ "$BING_RESP" = "302" ] || [ "$BING_RESP" = "301" ]; then
    log "  ✅ Bing Ping 成功 (HTTP $BING_RESP)"
    SUCCESS_COUNT=$((SUCCESS_COUNT + 1))
else
    log "  ⚠️  Bing Ping 返回 HTTP $BING_RESP"
    log "     提示: Bing Webmaster Tools 需要 API Key，建议手动提交"
fi

# === 额外：百度主动推送（如果有 token） ===
# 如果您有百度站长平台的 token，取消下面的注释并填入token
# BAIDU_TOKEN="your_baidu_token_here"
# if [ -n "$BAIDU_TOKEN" ]; then
#     log ""
#     log "📌 百度主动推送（API方式）..."
#     BAIDU_API="http://data.zz.baidu.com/urls?site=${SITE_URL}&token=${BAIDU_TOKEN}"
#     echo "$SITE_URL" | curl -s -H 'Content-Type:text/plain' --data-binary @- "$BAIDU_API"
# fi

# === 汇总 ===
log ""
log "══════════════════════════════════════════════"
log "  🏁 SEO Ping 完成"
log "  成功: ${SUCCESS_COUNT}/${TOTAL_COUNT}"
log "  站点: $SITE_URL"
log "  Sitemap: $SITEMAP_URL"
log "  日志: $LOG_FILE"
log "══════════════════════════════════════════════"

exit 0
