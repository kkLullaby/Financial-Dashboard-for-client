#!/bin/bash
# ====================================
# 启动量化狙击大屏 + Cloudflare Tunnel
# ====================================

APP_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
STREAMLOG="/tmp/streamlit_app.log"
TUNNEL_LOG="/tmp/cloudflared_streamlit.log"
DEPLOY_ENV_FILE="${DEPLOY_ENV_FILE:-${APP_DIR}/.deploy.env}"

if [ -f "${DEPLOY_ENV_FILE}" ]; then
    # Load deploy settings such as tunnel name and public domain.
    set -a
    . "${DEPLOY_ENV_FILE}"
    set +a
fi

CF_TUNNEL_NAME="${CF_TUNNEL_NAME:-stock-quant-screen}"
CF_CONFIG_FILE="${CF_CONFIG_FILE:-$HOME/.cloudflared/config.yml}"
PUBLIC_DOMAIN="${PUBLIC_DOMAIN:-}"
TUNNEL_READY=0

# 颜色
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

echo "======================================"
echo "🚀 启动量化狙击大屏 + Cloudflare Tunnel"
echo "======================================"

# 1. 停止旧进程
echo -e "${YELLOW}[1/4]${NC} 清理旧进程..."
pkill -f "streamlit run" 2>/dev/null && echo "  ✓ 已停止旧 Streamlit"
pkill -f "cloudflared tunnel run ${CF_TUNNEL_NAME}" 2>/dev/null && echo "  ✓ 已停止旧 Tunnel"
sleep 2

# 2. 启动 Streamlit
echo -e "${YELLOW}[2/4]${NC} 启动 Streamlit 应用..."
cd "${APP_DIR}"
nohup streamlit run app.py --server.port 8501 --server.address 0.0.0.0 > "${STREAMLOG}" 2>&1 &
STREAM_PID=$!
sleep 5

if curl -s http://localhost:8501 > /dev/null; then
    echo -e "  ${GREEN}✓ Streamlit 已启动${NC} (PID: ${STREAM_PID})"
else
    echo -e "  ${YELLOW}⚠ Streamlit 启动中...${NC}"
    sleep 5
fi

# 3. 启动 Cloudflare Tunnel
echo -e "${YELLOW}[3/4]${NC} 启动 Cloudflare Tunnel..."
if ! command -v cloudflared &> /dev/null; then
    echo -e "  ${YELLOW}⚠ cloudflared 未安装，跳过 Tunnel${NC}"
elif [ ! -f "${CF_CONFIG_FILE}" ]; then
    echo -e "  ${RED}✗ 未找到 Cloudflare 配置: ${CF_CONFIG_FILE}${NC}"
    echo -e "  ${YELLOW}  请先创建命名隧道并配置 credentials-file 与 ingress${NC}"
else
    nohup cloudflared tunnel --config "${CF_CONFIG_FILE}" run "${CF_TUNNEL_NAME}" --loglevel info > "${TUNNEL_LOG}" 2>&1 &
    TUNNEL_PID=$!
    sleep 6
    if ps -p "${TUNNEL_PID}" > /dev/null; then
        echo -e "  ${GREEN}✓ Tunnel 已启动${NC} (PID: ${TUNNEL_PID})"
        TUNNEL_READY=1
    else
        echo -e "  ${RED}✗ Tunnel 启动失败，请检查日志: ${TUNNEL_LOG}${NC}"
    fi
fi

# 4. 输出访问地址
echo -e "${YELLOW}[4/4]${NC} 输出访问地址..."
if [ "${TUNNEL_READY}" -eq 1 ] && [ -n "${PUBLIC_DOMAIN}" ]; then
    TUNNEL_URL="https://${PUBLIC_DOMAIN}"
else
    TUNNEL_URL=""
fi

echo ""
echo "======================================"
if [ "${TUNNEL_READY}" -eq 1 ]; then
    echo -e "${GREEN}✓ 服务已启动（本地 + 公网）${NC}"
else
    echo -e "${YELLOW}⚠ 服务部分启动（仅本地）${NC}"
fi
echo "======================================"
echo ""
echo "📊 本地访问: http://localhost:8501"
if [ -n "${TUNNEL_URL}" ]; then
    echo "🌐 公网访问: ${TUNNEL_URL}"
else
    echo "🌐 公网访问: 未就绪（请先完成 cloudflared 登录、隧道创建和 config.yml 生成）"
fi
echo ""
echo "📝 日志位置:"
echo "  • Streamlit: ${STREAMLOG}"
echo "  • Tunnel: ${TUNNEL_LOG}"
echo ""
echo "======================================"

# 保存 URL
echo "${TUNNEL_URL}" > "${APP_DIR}/tunnel_url.txt"
