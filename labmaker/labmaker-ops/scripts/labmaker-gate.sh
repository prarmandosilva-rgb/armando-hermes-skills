#!/usr/bin/env bash
# Gates de qualidade num worktree isolado do LabMaker. Nunca deploya, nunca push.
# Uso: labmaker-gate.sh <branch> [--build] [--pytest-alvo "tests/test_x.py"]
set -uo pipefail

REPO=/home/armando/backend
WT_ROOT=/home/armando/labmaker-worktrees
BRANCH="${1:?uso: labmaker-gate.sh <branch> [--build] [--pytest-alvo <caminho>]}"
shift || true
BUILD=0; PYTEST_ALVO="tests"
while [ $# -gt 0 ]; do
  case "$1" in
    --build) BUILD=1 ;;
    --pytest-alvo) PYTEST_ALVO="$2"; shift ;;
    *) echo "flag desconhecida: $1"; exit 2 ;;
  esac; shift
done

WT="$WT_ROOT/$BRANCH"
mkdir -p "$WT_ROOT"
if [ ! -e "$WT/.git" ]; then
  if git -C "$REPO" show-ref --verify --quiet "refs/heads/$BRANCH"; then
    git -C "$REPO" worktree add "$WT" "$BRANCH" >/dev/null 2>&1 || { echo "FALHA ao criar worktree"; exit 1; }
  else
    git -C "$REPO" worktree add -b "$BRANCH" "$WT" HEAD >/dev/null 2>&1 || { echo "FALHA ao criar worktree"; exit 1; }
  fi
fi

# node_modules fica só como submount no gate de tsc (não polui o worktree)
if [ -L "$WT/frontend/node_modules" ]; then rm -f "$WT/frontend/node_modules"; fi
# .env vazio: mountpoint do env de teste (gitignored, não versionado)
[ -e "$WT/.env" ] || touch "$WT/.env"

FAIL=0
echo "== worktree: $WT (branch $BRANCH) =="
git -C "$WT" --no-pager diff --stat HEAD | tail -20

echo; echo "== gate 1/3: tsc (node:20-alpine) =="
# worktree rw: bind :ro nao aceita submount do node_modules
tsc_out=$(docker run --rm -v "$WT/frontend":/app \
  -v "$REPO/frontend/node_modules":/app/node_modules:ro -w /app node:20-alpine \
  sh -c "./node_modules/.bin/tsc --noEmit --incremental false -p tsconfig.json && echo TSC_OK" 2>&1)
tsc_st=$?
echo "$tsc_out" | tail -3
if [ "$tsc_st" -eq 0 ] && printf '%s' "$tsc_out" | grep -q TSC_OK; then echo "tsc: OK"; else echo "tsc: FALHOU (exit $tsc_st)"; FAIL=1; fi

echo; echo "== gate 2/3: pytest ($PYTEST_ALVO) =="
pytest_out=$(docker run --rm --network armando_default \
  -v "$WT":/src:ro -v /home/armando/.labmaker-src.env:/src/.env:ro \
  --env-file /home/armando/.labmaker-test.env armando-api:deploy-v8.1 \
  sh -c "pip install -q --disable-pip-version-check pytest >/dev/null 2>&1 && cd /src && python -m pytest $PYTEST_ALVO -q" 2>&1)
pytest_st=$?
echo "$pytest_out" | tail -8
if [ "$pytest_st" -eq 0 ]; then echo "pytest: OK"; else echo "pytest: FALHOU (exit $pytest_st)"; FAIL=1; fi

echo
if [ "$BUILD" = "1" ]; then
  echo "== gate 3/3: build do frontend (sem deploy) =="
  IMG="armando-frontend:gate-$(date +%Y%m%d%H%M)"
  if docker build -q -t "$IMG" "$WT/frontend" >/dev/null 2>&1; then echo "build: OK ($IMG)"; else echo "build: FALHOU"; FAIL=1; fi
else
  echo "== gate 3/3: build do frontend — pulado (use --build) =="
fi

echo
if [ "$FAIL" = "1" ]; then echo "RESULTADO: REPROVADO"; exit 1; fi
echo "RESULTADO: APTO PARA AUDITORIA (nada foi deployado nem enviado)"
