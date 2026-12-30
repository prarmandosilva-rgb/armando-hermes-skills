#!/usr/bin/env bash
# Portão determinístico único da VPS (somente leitura).
#
# Reaproveita:
#   - checar-memoria.sh
#   - verificar-coerencia.sh
#   - jev doctor
# E verifica:
#   - symlinks quebrados (~/.local/bin, ~/.hermes/bin, ~/.hermes/skills)
#   - referências a /tmp/ em bin/, cron/jobs.json, jev/ e wrappers ~/.local/bin
#   - slugs aposentados (gemini-4-hydrogen, deepseek-v4.1-flash-1017) em configs ativas
#   - containers Docker essenciais (labmaker_frontend, labmaker_api, labmaker_db)
#   - serviços systemd (sistema e --user)
#   - git status sujo em ~/backend e ~/armando-hermes-skills (aviso informativo)
#
# Sai 0 quando não há falha crítica. Sai 1 se houver falha crítica.
set -uo pipefail

SCRIPTS_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
JEV_BIN="${JEV_BIN:-/home/armando/.hermes/bin/jev}"
MODO_QUIET=0
if [ "${1:-}" = "--quiet" ]; then
    MODO_QUIET=1
fi

CRITICOS=()
AVISOS=()

add_crit() { CRITICOS+=("$1"); }
add_warn() { AVISOS+=("$1"); }
log() { [ "$MODO_QUIET" -eq 0 ] && echo "$@"; return 0; }

log "=== AUDITORIA VPS ($(date '+%Y-%m-%d %H:%M:%S %Z')) ==="

# 1) Memória do Hermes
if mem_out=$(bash "$SCRIPTS_DIR/checar-memoria.sh" 2>&1); then
    log "[OK] memoria"
else
    add_crit "memoria: $(echo "$mem_out" | tr '\n' ' ' | sed 's/  */ /g')"
    log "[FALHA] memoria"
fi

# 2) Coerência repo <-> perfil de skills
if coh_out=$(bash "$SCRIPTS_DIR/verificar-coerencia.sh" 2>&1); then
    log "[OK] coerencia skills"
else
    add_warn "coerencia skills: $(echo "$coh_out" | grep '✗' | head -n 3 | tr '\n' ' ')"
    log "[AVISO] coerencia skills"
fi

# 3) Symlinks quebrados
broken_links=""
for d in /home/armando/.local/bin /home/armando/.hermes/bin /home/armando/.hermes/skills; do
    if [ ! -d "$d" ]; then
        add_warn "diretorio ausente: $d"
        continue
    fi
    hits=$(find "$d" -xtype l 2>/dev/null || true)
    [ -n "$hits" ] && broken_links+="$hits"$'\n'
done
if [ -n "$broken_links" ]; then
    add_crit "symlinks quebrados: $(echo "$broken_links" | tr '\n' ' ')"
    log "[FALHA] symlinks quebrados"
else
    log "[OK] symlinks"
fi

# 4) Referências a /tmp/ em configs/wrappers ativos
tmp_refs=""
for alvo in /home/armando/.hermes/bin /home/armando/.hermes/cron/jobs.json /home/armando/.hermes/jev/routing.json; do
    if [ -e "$alvo" ]; then
        hit=$(grep -rnE '/tmp/' "$alvo" 2>/dev/null | head -n 5 || true)
        [ -n "$hit" ] && tmp_refs+="$hit"$'\n'
    fi
done
# wrappers pequenos em ~/.local/bin (ignora binários ELF)
for f in /home/armando/.local/bin/*; do
    [ -f "$f" ] || continue
    [ -L "$f" ] && continue
    head -c 4 "$f" 2>/dev/null | grep -q $'\x7fELF' && continue
    hit=$(grep -nE '/tmp/' "$f" 2>/dev/null || true)
    [ -n "$hit" ] && tmp_refs+="$f: $hit"$'\n'
done
if [ -n "$tmp_refs" ]; then
    add_crit "referencia a /tmp/ encontrada: $(echo "$tmp_refs" | head -n 3 | tr '\n' ' ')"
    log "[FALHA] referencias /tmp/"
else
    log "[OK] sem referencias /tmp/"
fi

# 5) Slugs aposentados em configs ativas
APOSENTADOS_RE='gemini-4-hydrogen|deepseek-v4\.1-flash-1017'
slug_hits=""
for cfg in \
    /home/armando/.hermes/config.yaml \
    /home/armando/.hermes/jev/routing.json \
    /home/armando/backend/.env \
    /home/armando/.config/opencode/opencode.json
do
    [ -f "$cfg" ] || continue
    hit=$(grep -nE "$APOSENTADOS_RE" "$cfg" 2>/dev/null | grep -vE '^[0-9]+:\s*#' || true)
    [ -n "$hit" ] && slug_hits+="$cfg: $(echo "$hit" | head -n 2 | tr '\n' ' ') "
done
if [ -n "$slug_hits" ]; then
    add_crit "slug aposentado em config ativa: $slug_hits"
    log "[FALHA] slugs aposentados"
else
    log "[OK] slugs ativos"
fi

# 6) Jev doctor
if [ -z "${OPENROUTER_API_KEY:-}" ] && [ -f /home/armando/.hermes/.env ]; then
    OPENROUTER_API_KEY="$(grep -E '^OPENROUTER_API_KEY=' /home/armando/.hermes/.env | tail -n1 | cut -d= -f2- | tr -d '\r' || true)"
    [ -n "$OPENROUTER_API_KEY" ] && export OPENROUTER_API_KEY
fi
if [ ! -x "$JEV_BIN" ]; then
    add_crit "jev CLI ausente ou nao executavel: $JEV_BIN"
    log "[FALHA] jev CLI"
else
    if jev_out=$("$JEV_BIN" doctor 2>/dev/null); then
        reachable=$(python3 -c 'import json,sys
try:
    d=json.loads(sys.stdin.read())
    print("ok" if d.get("jev",{}).get("reachable") else "down")
    for w in d.get("routing",{}).get("warnings",[]):
        print("WARN:"+w)
except Exception as e:
    print("err:"+str(e))' <<< "$jev_out")
        status_jev=$(echo "$reachable" | head -n 1)
        if [ "$status_jev" = "ok" ]; then
            log "[OK] jev doctor (reachable)"
        else
            add_crit "jev doctor falhou ($status_jev)"
            log "[FALHA] jev doctor"
        fi
        while IFS= read -r wline; do
            [ -n "$wline" ] && add_warn "jev: ${wline#WARN:}"
        done < <(echo "$reachable" | grep '^WARN:' || true)
    else
        add_crit "jev doctor exit != 0"
        log "[FALHA] jev doctor"
    fi
fi

# 7) Docker containers essenciais
docker_ok=1
for c in labmaker_frontend labmaker_api labmaker_db; do
    st=$(docker inspect -f '{{.State.Status}}' "$c" 2>/dev/null || echo "missing")
    if [ "$st" != "running" ]; then
        docker_ok=0
        add_crit "container $c=$st"
        log "[FALHA] container $c=$st"
    fi
done
[ "$docker_ok" -eq 1 ] && log "[OK] containers docker"

# 8) Serviços systemd (sistema e --user)
systemd_ok=1
for s in docker cloudflared tailscaled; do
    st=$(systemctl is-active "$s" 2>/dev/null || true)
    st="${st:-inactive}"
    if [ "$st" != "active" ]; then
        systemd_ok=0
        add_crit "systemd $s=$st"
        log "[FALHA] systemd $s=$st"
    fi
done
if [ -z "${XDG_RUNTIME_DIR:-}" ]; then
    export XDG_RUNTIME_DIR="/run/user/$(id -u)"
fi
if [ -z "${DBUS_SESSION_BUS_ADDRESS:-}" ] && [ -S "${XDG_RUNTIME_DIR}/bus" ]; then
    export DBUS_SESSION_BUS_ADDRESS="unix:path=${XDG_RUNTIME_DIR}/bus"
fi
for u in orbita-control ds-english hermes-gateway; do
    st=$(systemctl --user is-active "$u" 2>/dev/null || true)
    st="${st:-inactive}"
    if [ "$st" != "active" ]; then
        systemd_ok=0
        add_crit "systemd --user $u=$st"
        log "[FALHA] systemd --user $u=$st"
    fi
done
[ "$systemd_ok" -eq 1 ] && log "[OK] servicos systemd"

# 9) Git status (informativo, não bloqueia)
for repo in /home/armando/backend /home/armando/armando-hermes-skills; do
    [ -d "$repo/.git" ] || continue
    gs=$(git -C "$repo" status --short 2>/dev/null | wc -l | tr -d ' ')
    if [ "${gs:-0}" -gt 0 ]; then
        add_warn "git sujo: $(basename "$repo") ($gs entrada(s))"
    fi
done

if [ "${#AVISOS[@]}" -gt 0 ] && [ "$MODO_QUIET" -eq 0 ]; then
    echo "--- AVISOS (${#AVISOS[@]}) ---"
    for a in "${AVISOS[@]}"; do echo "  - $a"; done
fi

if [ "${#CRITICOS[@]}" -gt 0 ]; then
    echo "FALHA (${#CRITICOS[@]} critica(s)):"
    for c in "${CRITICOS[@]}"; do echo "  - $c"; done
    exit 1
fi

log "RESULTADO: OK (0 criticos, ${#AVISOS[@]} aviso(s))"
exit 0
