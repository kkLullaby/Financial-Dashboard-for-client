#!/bin/bash
set -euo pipefail

APP_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
DEPLOY_ENV_FILE="${DEPLOY_ENV_FILE:-${APP_DIR}/.deploy.env}"

if [ ! -f "${DEPLOY_ENV_FILE}" ]; then
  echo "[ERR] Missing deploy env: ${DEPLOY_ENV_FILE}"
  echo "      Create it from .deploy.env.example first."
  exit 1
fi

set -a
. "${DEPLOY_ENV_FILE}"
set +a

CF_TUNNEL_NAME="${CF_TUNNEL_NAME:-}"
CF_CONFIG_FILE="${CF_CONFIG_FILE:-$HOME/.cloudflared/config.yml}"
PUBLIC_DOMAIN="${PUBLIC_DOMAIN:-}"

if [ -z "${CF_TUNNEL_NAME}" ] || [ -z "${PUBLIC_DOMAIN}" ]; then
  echo "[ERR] CF_TUNNEL_NAME/PUBLIC_DOMAIN must be set in .deploy.env"
  exit 1
fi

if ! command -v cloudflared >/dev/null 2>&1; then
  echo "[ERR] cloudflared is not installed"
  exit 1
fi

echo "[OK] cloudflared found"

if [ ! -f "${CF_CONFIG_FILE}" ]; then
  echo "[ERR] Missing cloudflared config: ${CF_CONFIG_FILE}"
  exit 1
fi

echo "[OK] config file exists: ${CF_CONFIG_FILE}"

CRED_FILE="$(sed -n 's/^[[:space:]]*credentials-file:[[:space:]]*//p' "${CF_CONFIG_FILE}" | head -n1)"
if [ -z "${CRED_FILE}" ]; then
  echo "[ERR] credentials-file is missing in ${CF_CONFIG_FILE}"
  exit 1
fi

if [ ! -f "${CRED_FILE}" ]; then
  echo "[ERR] Tunnel credentials not found: ${CRED_FILE}"
  echo "      Run: cloudflared tunnel create ${CF_TUNNEL_NAME}"
  exit 1
fi

echo "[OK] tunnel credentials found: ${CRED_FILE}"

if ! grep -q "${PUBLIC_DOMAIN}" "${CF_CONFIG_FILE}"; then
  echo "[WARN] PUBLIC_DOMAIN not found in config ingress hostname"
else
  echo "[OK] ingress hostname includes ${PUBLIC_DOMAIN}"
fi

if curl -fsS "http://localhost:8501" >/dev/null; then
  echo "[OK] local streamlit reachable: http://localhost:8501"
else
  echo "[WARN] local streamlit is not reachable on 8501"
fi

if pgrep -f "cloudflared tunnel.*${CF_TUNNEL_NAME}" >/dev/null; then
  echo "[OK] named tunnel process is running: ${CF_TUNNEL_NAME}"
else
  echo "[WARN] named tunnel process not detected"
fi

echo "[INFO] DNS check"
if command -v dig >/dev/null 2>&1; then
  dig +short "${PUBLIC_DOMAIN}" || true
else
  echo "[WARN] dig not installed, skip DNS query"
fi

echo "[INFO] HTTPS check"
if curl -I --max-time 10 "https://${PUBLIC_DOMAIN}" >/dev/null 2>&1; then
  echo "[OK] public domain responds: https://${PUBLIC_DOMAIN}"
else
  echo "[WARN] public domain does not respond yet"
fi

echo "[DONE] verification finished"
