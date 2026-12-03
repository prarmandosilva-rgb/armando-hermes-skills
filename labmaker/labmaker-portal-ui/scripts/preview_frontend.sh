#!/usr/bin/env bash
# Empilha frontend de um worktree num container temporario (porta 8099) e
# aponta o nginx para a API que ja esta rodando. Nao toca em producao.
#
#   bash preview_frontend.sh /home/armando/labmaker-worktrees/<branch> [porta]
set -euo pipefail

DIR="${1:?uso: preview_frontend.sh <diretorio-do-worktree> [porta]}"
PORTA="${2:-8099}"
NOME="front_preview"

cd "$DIR/frontend"
docker build -q -t labmaker-front-preview . >/dev/null

# o nginx do frontend faz proxy de /api para labmaker_api:8000
cp nginx.conf /tmp/nginx_preview.conf
docker rm -f "$NOME" >/dev/null 2>&1 || true
docker run -d --name "$NOME" --network armando_default -p "$PORTA:80" \
  -v /tmp/nginx_preview.conf:/etc/nginx/conf.d/default.conf:ro \
  labmaker-front-preview >/dev/null

echo "preview em http://127.0.0.1:$PORTA  (container $NOME)"
