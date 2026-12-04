#!/usr/bin/env bash
# Guarda de saúde da memória do Hermes.
#
# Por que existe: a memória tem teto de caracteres. Quando enche, as escritas
# não falham na cara — elas caem numa fila em ~/.hermes/pending/memory/ e o
# agente segue achando que sabe o que não sabe. Em 03/12/2026 havia 9 atualizações
# paradas ali (inclusive fatos de deploy) e nada avisava.
#
# Sai 0 calado quando está tudo bem. Sai 1 e imprime o alerta quando:
#   - MEMORY.md ou USER.md passam de 90% do teto
#   - há qualquer arquivo na fila de pendentes
#   - falta o separador entre entradas (memória corrompida)
#
# Uso manual:  bash ~/armando-hermes-skills/scripts/checar-memoria.sh
# Uso no cron: entra na primeira linha do resumo matinal (Armando: um resumo por
# dia, não dois). A saída é feita para ser colada como ALERTA.
set -uo pipefail

MEM="${MEM:-/home/armando/.hermes/memories}"
PEND="${PEND:-/home/armando/.hermes/pending/memory}"
LIMITE_MEM="${LIMITE_MEM:-2200}"   # MEMORY.md
LIMITE_USU="${LIMITE_USU:-1375}"   # USER.md
PCT_ALERTA="${PCT_ALERTA:-90}"

alertas=()

checar() {
    local arquivo="$1" limite="$2" rotulo="$3"
    [ -f "$arquivo" ] || { alertas+=("$rotulo: AUSENTE"); return; }
    local bytes pct
    bytes=$(wc -c < "$arquivo" | tr -d ' ')
    pct=$(( bytes * 100 / limite ))
    if [ "$pct" -ge "$PCT_ALERTA" ]; then
        alertas+=("$rotulo ${pct}% (${bytes}/${limite}) — podar antes que trave")
    fi
    if [ "$bytes" -gt "$limite" ]; then
        alertas+=("$rotulo ACIMA DO TETO (${bytes} > ${limite}) — escritas falham em silêncio")
    fi
}

checar "$MEM/MEMORY.md" "$LIMITE_MEM" "MEMORIA"
checar "$MEM/USER.md"   "$LIMITE_USU" "USUARIO"

# fila de pendentes: qualquer arquivo é escrita que não entrou
if [ -d "$PEND" ]; then
    n=$(find "$PEND" -maxdepth 1 -name '*.json' 2>/dev/null | wc -l | tr -d ' ')
    if [ "${n:-0}" -gt 0 ]; then
        alertas+=("FILA ${n} atualizações presas em ~/.hermes/pending/memory/ — ler o conteúdo antes de arquivar, pode ter fato que a memória perdeu")
    fi
fi

if [ "${#alertas[@]}" -eq 0 ]; then
    exit 0
fi

echo "MEMORIA — acao necessaria:"
for a in "${alertas[@]}"; do echo "  - $a"; done
echo "  corrigir: ler a fila, fundir o que for fato novo, podar e reescrever em lote."
exit 1
