#!/bin/bash
# ====================================
# 自动启动量化看板服务
# 每天交易时段自动运行
# ====================================

APP_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
LOG_FILE="/tmp/auto_start_stock.log"
DEPLOY_ENV_FILE="${DEPLOY_ENV_FILE:-${APP_DIR}/.deploy.env}"

if [ -f "${DEPLOY_ENV_FILE}" ]; then
    # Keep startup scripts aligned with a single deploy config source.
    set -a
    . "${DEPLOY_ENV_FILE}"
    set +a
fi

CF_TUNNEL_NAME="${CF_TUNNEL_NAME:-stock-quant-screen}"
CF_CONFIG_FILE="${CF_CONFIG_FILE:-$HOME/.cloudflared/config.yml}"
PUBLIC_DOMAIN="${PUBLIC_DOMAIN:-}"

log_msg() {
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] $1" | tee -a "$LOG_FILE"
}

# 检查是否已有进程运行
if pgrep -f "streamlit.*app.py" > /dev/null; then
    log_msg "服务已在运行中，跳过启动"
    exit 0
fi

log_msg "🚀 启动量化看板服务..."

# 启动 Streamlit
cd "${APP_DIR}"
nohup streamlit run app.py --server.port 8501 --server.address 0.0.0.0 --browser.gatherUsageStats false > /tmp/streamlit_app.log 2>&1 &
STREAM_PID=$!
sleep 5

# 启动 Cloudflare Tunnel
if ! command -v cloudflared &> /dev/null; then
    log_msg "⚠️ cloudflared 未安装，跳过 Tunnel 启动"
    log_msg "✅ Streamlit 本地服务已启动 (PID: ${STREAM_PID})"
else
    if [ ! -f "${CF_CONFIG_FILE}" ]; then
        log_msg "❌ 未找到 Cloudflare 配置: ${CF_CONFIG_FILE}"
        log_msg "请先完成命名隧道配置后再启动"
        exit 1
    fi

    nohup cloudflared tunnel --config "${CF_CONFIG_FILE}" run "${CF_TUNNEL_NAME}" --loglevel info > /tmp/cloudflared_streamlit.log 2>&1 &
    TUNNEL_PID=$!
    sleep 6

    if ps -p "${TUNNEL_PID}" > /dev/null; then
        if [ -n "${PUBLIC_DOMAIN}" ]; then
            TUNNEL_URL="https://${PUBLIC_DOMAIN}"
        else
            TUNNEL_URL=""
        fi
        echo "${TUNNEL_URL}" > "${APP_DIR}/tunnel_url.txt"
        if [ -n "${TUNNEL_URL}" ]; then
            log_msg "✅ 服务已启动: ${TUNNEL_URL}"
        else
            log_msg "✅ 服务已启动 (未设置 PUBLIC_DOMAIN，tunnel_url.txt 暂为空)"
        fi
    else
        log_msg "❌ Cloudflare Tunnel 启动失败，请检查 /tmp/cloudflared_streamlit.log"
        exit 1
    fi
fi