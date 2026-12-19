#!/usr/bin/env bash
# Camada pré-mudança via JEV (`jev gate check --policy gate-ask --dry-run`).
# Devolve risco estimado (baixo/medio/alto), sinal de quebra e recomendação (seguir/revisar/parar).
# Uso: bash jev-pre-check.sh "<comando ou descricao da mudanca>" [tarefa]
set -uo pipefail

JEV_BIN="${JEV_BIN:-/home/armando/.hermes/bin/jev}"
CMD="${1:-}"
TASK="${2:-manutencao controlada VPS}"

if [ -z "$CMD" ]; then
    echo "uso: $0 \"<comando>\" [tarefa]" >&2
    exit 2
fi

err_file=$(mktemp "${TMPDIR:-/home/armando/.hermes/cache/scratch}/jev-pre-check.XXXXXX")
trap 'rm -f "$err_file"' EXIT

raw=$("$JEV_BIN" gate check --tool terminal --command "$CMD" --task "$TASK" --policy gate-ask --dry-run 2>"$err_file") || {
    err_txt=$(cat "$err_file" 2>/dev/null || true)
    echo "jev-pre-check erro: ${raw}${err_txt:+ | stderr: $err_txt}" >&2
    exit 1
}

python3 - "$raw" <<'PY'
import json, sys

try:
    data = json.loads(sys.argv[1])
except Exception as e:
    print(json.dumps({
        "erro": "json_invalido",
        "detalhe": sys.argv[1][:400],
        "excecao": str(e),
    }, ensure_ascii=False))
    sys.exit(1)

action = data.get("action") or data.get("decision") or "no_opinion"
# Traduz ação do JEV para risco/recomendação em português
mapa = {
    "approve": ("baixo", "seguir"),
    "no_opinion": ("medio", "revisar"),
    "ask_human": ("alto", "revisar"),
    "deny": ("alto", "parar"),
}
risco, rec = mapa.get(str(action), ("medio", "revisar"))

readings = data.get("readings") or data.get("scores") or {}
print(json.dumps({
    "acao_jev": action,
    "risco": risco,
    "recomendacao": rec,
    "motivo": data.get("reason") or data.get("why") or "",
    "leituras": readings,
}, ensure_ascii=False, indent=2))
PY
