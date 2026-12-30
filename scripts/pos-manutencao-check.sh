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

HERMES_BIN="/home/armando/.local/bin/hermes"
TELEGRAM_TARGET="telegram:8730565236"
ENV_TG_SEND() {
    local body="$1"
    if [ -f "$ENV_FILE" ]; then
        BOT_TOKEN=$(grep -E '^TELEGRAM_BOT_TOKEN=' "$ENV_FILE" | head -n 1 | cut -d= -f2- | tr -d "\"'")
        CHAT_ID=$(grep -E '^TELEGRAM_CHAT_ID=' "$ENV_FILE" | head -n 1 | cut -d= -f2- | tr -d "\"'")
        if [ -n "${BOT_TOKEN:-}" ] && [ -n "${CHAT_ID:-}" ]; then
            if ! curl -sS -m 15 -X POST "https://api.telegram.org/bot${BOT_TOKEN}/sendMessage" \
                --data-urlencode "chat_id=${CHAT_ID}" \
                --data-urlencode "text=${body}" > /dev/null 2>>"$LOG_FILE"; then
                echo "AVISO: falha ao enviar alerta Telegram em $TS" >> "$LOG_FILE"
            fi
        fi
    fi
}

# Primeiro aciona o Hermes para investigar, corrigir o que for seguro e relatar.
RELATORIO=""
if [ -x "$HERMES_BIN" ]; then
    PROMPT="Alerta automático pós-manutenção/reboot na VPS ($TS).
Diagnostique a causa real antes de relatar:
$MSG

Procedimento:
1) Verifique o estado real dos serviços/containers afetados e os logs recentes (e, se for reboot, cheque uptime/last -x reboot).
2) Tome providências seguras imediatamente se algum serviço systemd --user ou container estiver caído (ex.: systemctl --user restart <serviço>, docker start <container>) e rode novamente bash $SCRIPTS_DIR/auditar-vps.sh --quiet.
3) Regras rígidas: NÃO use sudo, NÃO exclua dados, NÃO mexa no banco prod nem edite/commite em /home/armando/backend, NÃO altere credenciais. Se o problema exigir ação de risco, apenas relate e peça aprovação ao Armando.
4) Responda em português, curto e direto para envio no Telegram: o que aconteceu, o que você fez e o status final."
    if RELATORIO=$(timeout 180 "$HERMES_BIN" -z "$PROMPT" 2>>"$LOG_FILE"); then
        RELATORIO="$(echo "$RELATORIO" | sed '/^[[:space:]]*$/d')"
    else
        echo "AVISO: hermes -z falhou em $TS; usando alerta fallback" >> "$LOG_FILE"
        RELATORIO=""
    fi
fi

if [ -n "$RELATORIO" ]; then
    if ! "$HERMES_BIN" send -t "$TELEGRAM_TARGET" "$RELATORIO" >> "$LOG_FILE" 2>&1; then
        ENV_TG_SEND "$RELATORIO"
    fi
else
    ENV_TG_SEND "$MSG"$'\n'"(Obs.: Hermes não respondeu para investigar automaticamente; verifique a VPS.)"
fi

exit 1
