#!/usr/bin/env bash
# Gatilho automático pós-manutenção / pós-reboot.
# Roda auditar-vps.sh + triar_logs_matinal.py e só alerta no Telegram se houver falha crítica.
# Uso: bash pos-manutencao-check.sh [--no-telegram]
set -uo pipefail

SCRIPTS_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
LOG_DIR="/home/armando/labmaker/logs"
LOG_FILE="$LOG_DIR/pos-manutencao.log"
ENV_FILE="/home/armando/backend/.env"
NO_TELEGRAM=0
[ "${1:-}" = "--no-telegram" ] && NO_TELEGRAM=1

mkdir -p "$LOG_DIR"
TS="$(date '+%Y-%m-%d %H:%M:%S %Z')"

audit_out=""
audit_rc=0
audit_out=$(bash "$SCRIPTS_DIR/auditar-vps.sh" 2>&1) || audit_rc=$?

triagem_out=""
triagem_rc=0
triagem_out=$(python3 "$SCRIPTS_DIR/triar_logs_matinal.py" 2>&1) || triagem_rc=$?

{
    echo "===== $TS (audit_rc=$audit_rc triagem_rc=$triagem_rc) ====="
    echo "$audit_out"
    echo "--- triagem ---"
    echo "$triagem_out"
} >> "$LOG_FILE"

if [ "$audit_rc" -eq 0 ] && [ "$triagem_rc" -eq 0 ]; then
    exit 0
fi

MSG="ALERTA pós-manutenção ($TS)"$'\n'
if [ "$audit_rc" -ne 0 ]; then
    MSG+="Auditoria VPS falhou:"$'\n'"$(echo "$audit_out" | grep -A 10 '^FALHA' | head -n 8)"$'\n'
fi
if [ "$triagem_rc" -ne 0 ]; then
    MSG+="Triagem de logs falhou: $(echo "$triagem_out" | tail -n 3)"
fi

if [ "$NO_TELEGRAM" -eq 1 ]; then
    echo "$MSG"
    exit 1
fi

# Lê apenas TELEGRAM_BOT_TOKEN e TELEGRAM_CHAT_ID sem source do .env
if [ -f "$ENV_FILE" ]; then
    BOT_TOKEN=$(grep -E '^TELEGRAM_BOT_TOKEN=' "$ENV_FILE" | head -n 1 | cut -d= -f2- | tr -d "\"'")
    CHAT_ID=$(grep -E '^TELEGRAM_CHAT_ID=' "$ENV_FILE" | head -n 1 | cut -d= -f2- | tr -d "\"'")
    if [ -n "${BOT_TOKEN:-}" ] && [ -n "${CHAT_ID:-}" ]; then
        if ! curl -sS -m 15 -X POST "https://api.telegram.org/bot${BOT_TOKEN}/sendMessage" \
            --data-urlencode "chat_id=${CHAT_ID}" \
            --data-urlencode "text=${MSG}" > /dev/null 2>>"$LOG_FILE"; then
            echo "AVISO: falha ao enviar alerta Telegram em $TS" >> "$LOG_FILE"
        fi
    fi
fi

exit 1
