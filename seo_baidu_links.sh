#!/bin/bash
# ============================================================
# 百度收录链接生成脚本
# 生成手动提交链接，方便登录百度站长平台/搜索引擎后台手动提交
#
# 用法:
#   bash /home/yxy/order-platform/seo_baidu_links.sh
# ============================================================

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
LOG_DIR="$SCRIPT_DIR/logs"
LINKS_FILE="$LOG_DIR/baidu_submit_links_$(date +%Y%m%d).txt"
mkdir -p "$LOG_DIR"

# 隧道URL文件
TUNNEL_URL_FILE="/tmp/opc_url.txt"
CLOUDFLARED_LOG="/tmp/cloudflared.log"

# === 获取站点URL ===
SITE_URL=""

if [ -f "$TUNNEL_URL_FILE" ]; then
    SITE_URL=$(cat "$TUNNEL_URL_FILE" | tr -d '\n' | tr -d ' ')
fi

if [ -z "$SITE_URL" ] && [ -f "$CLOUDFLARED_LOG" ]; then
    SITE_URL=$(grep -oP 'https://[a-z-]+\.trycloudflare\.com' "$CLOUDFLARED_LOG" | tail -1 | tr -d '\n')
fi

if [ -z "$SITE_URL" ]; then
    echo "❌ 无法获取站点URL"
    exit 1
fi

cat << EOF

══════════════════════════════════════════════════════════
    📋 百度/搜索引擎 手动提交链接
══════════════════════════════════════════════════════════

  当前站点: $SITE_URL
  Sitemap:  ${SITE_URL}/sitemap.xml

──────────────────────────────────────────────────────────
  🔗 百度站长平台（推荐）
──────────────────────────────────────────────────────────
  
  1. 登录百度站长平台:
     https://ziyuan.baidu.com/linksubmit/index

  2. 手动提交 sitemap:
     在「数据引入」→「链接提交」中输入:
     ${SITE_URL}/sitemap.xml

  3. 手动提交单条URL（sitemap方式）:
     https://ziyuan.baidu.com/linksubmit/url?sitemap=${SITE_URL}/sitemap.xml

  4. 百度收录查询:
     https://www.baidu.com/s?wd=site:${SITE_URL}

──────────────────────────────────────────────────────────
  🔗 Google Search Console
──────────────────────────────────────────────────────────

  1. 登录 Google Search Console:
     https://search.google.com/search-console

  2. 添加属性后提交 sitemap:
     ${SITE_URL}/sitemap.xml

  3. Google 收录查询:
     https://www.google.com/search?q=site:${SITE_URL}

──────────────────────────────────────────────────────────
  🔗 Bing Webmaster Tools
──────────────────────────────────────────────────────────
  
  1. 登录 Bing 站长工具:
     https://www.bing.com/webmasters

  2. 提交 sitemap:
     ${SITE_URL}/sitemap.xml

  3. Bing 收录查询:
     https://www.bing.com/search?q=site:${SITE_URL}

──────────────────────────────────────────────────────────
  🔗 搜狗站长平台
──────────────────────────────────────────────────────────

  1. 登录搜狗站长平台:
     https://zhanzhang.sogou.com/

  2. 提交 sitemap:
     ${SITE_URL}/sitemap.xml

──────────────────────────────────────────────────────────
  🔗 360站长平台
──────────────────────────────────────────────────────────

  1. 登录360站长平台:
     https://zhanzhang.so.com/

  2. 提交 sitemap:
     ${SITE_URL}/sitemap.xml

══════════════════════════════════════════════════════════

EOF

# === 生成链接文件（方便复制） ===
cat > "$LINKS_FILE" << FILEEOF
# 百度/搜索引擎手动提交链接
# 生成时间: $(date '+%Y-%m-%d %H:%M:%S')
# 站点: $SITE_URL

=== Sitemap URL ===
${SITE_URL}/sitemap.xml

=== 百度 ===
站长平台: https://ziyuan.baidu.com/linksubmit/index
Sitemap提交: https://ziyuan.baidu.com/linksubmit/url?sitemap=${SITE_URL}/sitemap.xml
收录查询: https://www.baidu.com/s?wd=site:${SITE_URL}

=== Google ===
Search Console: https://search.google.com/search-console
收录查询: https://www.google.com/search?q=site:${SITE_URL}

=== Bing ===
Webmaster Tools: https://www.bing.com/webmasters
收录查询: https://www.bing.com/search?q=site:${SITE_URL}

=== 搜狗 ===
站长平台: https://zhanzhang.sogou.com/

=== 360 ===
站长平台: https://zhanzhang.so.com/
FILEEOF

echo "  ✅ 链接已保存到: $LINKS_FILE"
echo ""
echo "  💡 建议: 首次使用请手动登录各站长平台添加网站并提交sitemap"
echo "         之后每天运行 seo_ping.sh 自动ping通知搜索引擎更新"
echo ""

exit 0
