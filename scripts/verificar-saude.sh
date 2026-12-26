#!/usr/bin/env bash
# Guarda de saúde das skills do Hermes.
#
# Por que existe: o repo `armando-hermes-skills` é a FONTE e os perfis recebem
# symlink. Deriva silenciosa (cópia editável no perfil, symlink quebrado,
# SKILLS.lock desatualizado, MCP fora do ar, memória entupida) só aparece
# quando alguém roda alguma coisa e falha. Este script roda sozinho no cron
# (04:15) e grita só quando há algo a corrigir.
#
# Blocos:
#   1. Repo <-> perfis (default, saude, research): symlink, não cópia
#   2. Duplicatas de nome de skill dentro de cada perfil
#   3. SKILLS.lock: hash sha256(12) de cada SKILL.md, faltas nos dois sentidos
#   4. MCPs: codebase-memory-mcp --version, py_compile + teste do mcp_pesquisas_vault
#   5. jev doctor: key.present tem de ser true
#   6. Memória: scripts/checar-memoria.sh
#   7. Higiene do repo: git status --porcelain (ignora __pycache__)
#
# Status por bloco: OK | AVISO | FALHA. Exit 1 se houver qualquer FALHA.
#
# Uso manual:  bash ~/armando-hermes-skills/scripts/verificar-saude.sh
# Cron:        ... verificar-saude.sh --quiet >> ~/.hermes/logs/saude-skills.log 2>&1
set -uo pipefail
# Cron usa PATH mínimo (/usr/bin:/bin), sem ~/.local/bin (onde vivem jev e codebase-memory-mcp).
export PATH="$HOME/.local/bin:/usr/local/bin:$PATH"

REPO="${REPO:-/home/armando/armando-hermes-skills}"
HERMES="${HERMES:-/home/armando/.hermes}"
PERFIL_DEFAULT="$HERMES/skills"
PERFIL_SAUDE="$HERMES/profiles/saude/skills"
PERFIL_RESEARCH="$HERMES/profiles/research/skills"
ENV_FILE="$HERMES/.env"
QUIET=0
[ "${1:-}" = "--quiet" ] && QUIET=1

falhas=0
avisos=0
saida=()

say()    { saida+=("$*"); }
ok()     { saida+=("  ✓ $*"); }
aviso()  { avisos=$((avisos + 1)); saida+=("  ! AVISO: $*"); }
erro()   { falhas=$((falhas + 1)); saida+=("  ✗ FALHA: $*"); }
bloco_fim() { # $1 = falhas do bloco, $2 = avisos do bloco
    if [ "$1" -gt 0 ]; then say "  => FALHA ($1)"
    elif [ "$2" -gt 0 ]; then say "  => AVISO ($2)"
    else say "  => OK"; fi
}

# ---------------------------------------------------------------- blocos 1-3
leitura=$(python3 - "$REPO" "$PERFIL_DEFAULT" "$PERFIL_SAUDE" "$PERFIL_RESEARCH" <<'PY'
import os, sys, hashlib, collections

repo, p_def, p_sau, p_res = sys.argv[1:5]
perfis = [("default", p_def), ("saude", p_sau), ("research", p_res)]

def repo_skills():
    out = {}
    for root, dirs, files in os.walk(repo):
        dirs[:] = [d for d in dirs if d not in (".git", "node_modules")]
        if "SKILL.md" in files:
            out[os.path.basename(root)] = os.path.relpath(root, repo).replace(os.sep, "/")
    return out

rskills = repo_skills()
repo_real = os.path.realpath(repo)
perfil_dirs = {os.path.realpath(p) for _, p in perfis}

def emit(tag, msg):
    print(f"{tag}\x1f{msg}")

# ---- bloco 1
b1f = b1a = 0
def b1err(m):
    global b1f; b1f += 1; emit("1F", m)
def b1ok(m):
    emit("1K", m)
def b1warn(m):
    global b1a; b1a += 1; emit("1W", m)

for nome, p in perfis:
    if not os.path.isdir(p):
        b1err(f"perfil {nome}: diretório ausente ({p})")
        continue
    encontrados = collections.defaultdict(list)
    quebrados = []
    cross = {}
    for root, dirs, files in os.walk(p, followlinks=False):
        if os.path.realpath(root).startswith(repo_real):
            dirs[:] = []
            continue
        for d in list(dirs) + list(files):
            fp = os.path.join(root, d)
            if d in files and os.path.islink(fp) and not os.path.exists(fp):
                quebrados.append(f"{os.path.relpath(fp, p)} -> {os.readlink(fp)}")
                continue
            if d not in dirs:
                continue
            if os.path.islink(fp):
                alvo = os.readlink(fp)
                rel = os.path.relpath(fp, p)
                if not os.path.exists(fp):
                    quebrados.append(f"{rel} -> {alvo}")
                    dirs.remove(d)
                    continue
                real = os.path.realpath(fp)
                if os.path.exists(os.path.join(fp, "SKILL.md")):
                    encontrados[d].append(("link", rel, real))
                if not real.startswith(repo_real):
                    # aponta para outro perfil? (outro skills dir conhecido)
                    for outro, op in perfis:
                        if outro != nome and real.startswith(os.path.realpath(op)):
                            cross.setdefault((nome, outro), []).append(d)
                dirs.remove(d)
        if "SKILL.md" in files and os.path.realpath(root) != os.path.realpath(p):
            encontrados[os.path.basename(root)].append(("dir", os.path.relpath(root, p), None))

    for (pn, outro), nomes in sorted(cross.items()):
        lista = ", ".join(sorted(nomes))
        b1warn(f"perfil {pn}: {len(nomes)} symlink(s) apontam para o perfil {outro}: {lista}")
    for q in quebrados:
        b1err(f"perfil {nome}: symlink quebrado {q}")
    if not quebrados:
        b1ok(f"perfil {nome}: zero symlinks quebrados")

    for rn in sorted(rskills):
        if rn not in encontrados:
            continue
        for tipo, rel, real in encontrados[rn]:
            if tipo == "dir":
                b1err(f"perfil {nome}: skill '{rn}' é cópia editável ({rel}), devia ser symlink para o repo")
            elif not real.startswith(repo_real):
                b1err(f"perfil {nome}: skill '{rn}' é symlink mas aponta para fora do repo ({real})")
    b1ok(f"perfil {nome}: {sum(1 for v in encontrados.values() for e in v if e[0]=='link' and e[2].startswith(repo_real))} skills do repo por symlink, sem cópia editável")

    # ---- bloco 2 (mesmo walk)
    dups = {k: v for k, v in encontrados.items() if len(v) > 1}
    if dups:
        for k, v in sorted(dups.items()):
            b1err(f"perfil {nome}: nome duplicado '{k}' em {[e[1] for e in v]}")
    else:
        b1ok(f"perfil {nome}: {len(encontrados)} nomes, zero duplicatas")

emit("1S", f"{b1f}|{b1a}")

# ---- bloco 3
b3f = 0
def b3err(m):
    global b3f; b3f += 1; emit("3F", m)
lock_path = os.path.join(repo, "SKILLS.lock")
lock = {}
if not os.path.isfile(lock_path):
    b3err("SKILLS.lock ausente no repo")
else:
    for line in open(lock_path, encoding="utf-8"):
        if "\t" not in line:
            continue
        p = line.rstrip("\n").split("\t")
        if len(p) != 6:
            b3err(f"SKILLS.lock: linha com {len(p)} colunas (esperado 6): {line.strip()[:60]}")
            continue
        lock[p[0]] = p

for nome, path in sorted(rskills.items()):
    f = os.path.join(repo, path, "SKILL.md")
    h = hashlib.sha256(open(f, "rb").read()).hexdigest()[:12]
    if nome not in lock:
        b3err(f"SKILLS.lock: skill do repo sem entrada: {nome} ({path})")
        continue
    if lock[nome][2] != path:
        b3err(f"SKILLS.lock: {nome} aponta para '{lock[nome][2]}', no repo está em '{path}'")
    if lock[nome][4] != h:
        b3err(f"SKILLS.lock: hash divergente em {nome}: lock={lock[nome][4]} atual={h}")
for nome in sorted(lock):
    if nome not in rskills:
        b3err(f"SKILLS.lock: entrada sem skill no repo: {nome} ({lock[nome][2]})")
if b3f == 0:
    emit("3K", f"SKILLS.lock: {len(lock)} entradas, todos os hashes sha256(12) batem")
emit("3S", f"{b3f}|0")
PY
)

bloco(){ # $1 = número, $2 = título
    say ""; say "== $1. $2"
}

bloco 1 "Repo <-> perfis (default, saude, research): symlink, não cópia"
b1f=0; b1a=0
while IFS=$'\x1f' read -r tag msg; do
    case "$tag" in
        1K) ok "$msg";;
        1W) aviso "$msg"; b1a=$((b1a+1));;
        1F) case "$msg" in *"nome duplicado"*) : ;; *) erro "$msg"; b1f=$((b1f+1));; esac;;
        1S) b1f_lock="${msg%%|*}"; b1a_lock="${msg##*|}";;
        3K) : ;;
        3F) : ;;
        3S) : ;;
    esac
done <<< "$leitura"
bloco_fim "$b1f" "$b1a"

say ""; say "== 2. Duplicatas de nome de skill por perfil"
dups_total=$(printf '%s\n' "$leitura" | awk -F'\x1f' '$1=="1F" && /nome duplicado/ {n++} END{print n+0}')
if [ "$dups_total" -eq 0 ]; then
    for p in "$PERFIL_DEFAULT" "$PERFIL_SAUDE" "$PERFIL_RESEARCH"; do
        n=$(python3 -c "
import os,sys,collections
p=sys.argv[1]; see=collections.Counter()
for root,dirs,files in os.walk(p,followlinks=False):
    for d in list(dirs):
        fp=os.path.join(root,d)
        if os.path.islink(fp):
            if os.path.exists(os.path.join(fp,'SKILL.md')): see[d]+=1
            dirs.remove(d)
    if 'SKILL.md' in files: see[os.path.basename(root)]+=1
print(sum(1 for v in see.values() if v>1))
" "$p")
        [ "$n" -eq 0 ] || erro "perfil $(basename "$(dirname "$p")"): $n nome(s) duplicado(s)"
    done
    say "  ✓ zero duplicatas em default, saude, research"
    bloco_fim 0 0
else
    while IFS=$'\x1f' read -r tag msg; do
        [ "$tag" = "1F" ] && case "$msg" in *"nome duplicado"*) erro "$msg";; esac
    done <<< "$leitura"
    bloco_fim "$dups_total" 0
fi

say ""; say "== 3. SKILLS.lock x SKILL.md (sha256 12)"
b3f=0
while IFS=$'\x1f' read -r tag msg; do
    case "$tag" in
        3K) ok "$msg";;
        3F) erro "$msg"; b3f=$((b3f+1));;
    esac
done <<< "$leitura"
bloco_fim "$b3f" 0

# ------------------------------------------------------------------- bloco 4
say ""; say "== 4. MCPs"
b4f=0; b4a=0
if out=$(timeout 5 codebase-memory-mcp --version 2>&1); then
    ok "codebase-memory-mcp --version: $out"
else
    erro "codebase-memory-mcp --version falhou/timeout: ${out:-sem saída}"
    b4f=$((b4f+1))
fi
PYERR=$(mktemp); trap 'rm -f "$PYERR"' EXIT
if python3 -m py_compile "$REPO/scripts/mcp_pesquisas_vault.py" 2>"$PYERR" \
   && python3 -m py_compile "$REPO/scripts/test_mcp_pesquisas_vault.py" 2>>"$PYERR"; then
    ok "py_compile de scripts/mcp_pesquisas_vault.py (+ teste) ok"
else
    erro "py_compile falhou: $(head -3 "$PYERR" | tr '\n' ' ')"
    b4f=$((b4f+1))
fi
if out=$(cd "$REPO" && timeout 30 python3 scripts/test_mcp_pesquisas_vault.py 2>&1); then
    ok "test_mcp_pesquisas_vault.py: $(printf '%s' "$out" | tail -3 | tr '\n' ' ' | sed 's/  */ /g')"
else
    erro "test_mcp_pesquisas_vault.py falhou: $(printf '%s' "$out" | tail -3 | tr '\n' ' ')"
    b4f=$((b4f+1))
fi
bloco_fim "$b4f" "$b4a"

# ------------------------------------------------------------------- bloco 5
say ""; say "== 5. jev doctor (key.present)"
b5f=0
if ! command -v jev >/dev/null 2>&1; then
    erro "jev não está no PATH"
    b5f=1
else
    jev_out=$(set -a; [ -f "$ENV_FILE" ] && . "$ENV_FILE" >/dev/null 2>&1; set +a; timeout 25 jev doctor 2>&1)
    if printf '%s' "$jev_out" | python3 -c "
import json,sys
raw=sys.stdin.read()
try:
    d=json.loads(raw)
except Exception:
    sys.exit(2)
sys.exit(0 if d.get('key',{}).get('present') is True else 1)
"; then
        ok "jev doctor: key.present=true ($(printf '%s' "$jev_out" | python3 -c "
import json,sys
d=json.load(sys.stdin); k=d.get('key',{}); j=d.get('jev',{})
print(f\"provider={k.get('provider')} reachable={j.get('reachable')} latencia={j.get('latency_ms')}ms\")
" 2>/dev/null))"
    else
        erro "jev doctor: key.present != true ou saída inválida: $(printf '%s' "$jev_out" | head -c 200 | tr '\n' ' ')"
        b5f=1
    fi
fi
bloco_fim "$b5f" 0

# ------------------------------------------------------------------- bloco 6
say ""; say "== 6. Memória (scripts/checar-memoria.sh)"
b6f=0
if [ ! -f "$REPO/scripts/checar-memoria.sh" ]; then
    erro "scripts/checar-memoria.sh ausente"
    b6f=1
elif out=$(bash "$REPO/scripts/checar-memoria.sh" 2>&1); then
    ok "memória sem alertas (MEMORY.md/USER.md abaixo do teto, fila vazia)"
else
    erro "memória: $(printf '%s' "$out" | tr '\n' ' ' | head -c 300)"
    b6f=1
fi
bloco_fim "$b6f" 0

# ------------------------------------------------------------------- bloco 7
say ""; say "== 7. Higiene do repo (git status, ignora __pycache__)"
b7f=0; b7a=0
if ! git -C "$REPO" rev-parse --git-dir >/dev/null 2>&1; then
    erro "repo não é um repositório git: $REPO"
    b7f=1
else
    status=$(git -C "$REPO" status --porcelain 2>/dev/null | grep -v '__pycache__' || true)
    if [ -z "$status" ]; then
        ok "árvore limpa"
    else
        n=$(printf '%s\n' "$status" | wc -l | tr -d ' ')
        aviso "$n caminho(s) com alteração não commitada"
        b7a=$((b7a+1))
        while IFS= read -r l; do say "      $l"; done <<< "$(printf '%s\n' "$status" | head -10)"
    fi
fi
bloco_fim "$b7f" "$b7a"

# --------------------------------------------------------------------- saída
say ""
if [ "$falhas" -gt 0 ]; then
    say "SAUDE: FALHA — $falhas falha(s), $avisos aviso(s)."
else
    if [ "$avisos" -gt 0 ]; then say "SAUDE: AVISO — 0 falhas, $avisos aviso(s)."
    else say "SAUDE: OK — 0 falhas, 0 avisos."; fi
fi

if [ "$QUIET" -eq 1 ]; then
    printf '%s\n' "${saida[@]}" | grep -E 'FALHA|AVISO|SAUDE:' || true
else
    printf '%s\n' "${saida[@]}"
fi

[ "$falhas" -eq 0 ] && exit 0
exit 1
