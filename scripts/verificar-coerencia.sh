#!/usr/bin/env bash
# Verifica a coerência entre o repo de skills e o perfil do Hermes.
#
# Regra: o repo é a FONTE. Skill própria entra no perfil por SYMLINK — nunca
# por cópia editável. Cópia editável vira duas verdades, e foi assim que
# `agent-reach`, `browser-use` e `labmaker-artefato` divergiram em 03/12/2026.
#
# Sai 0 se tudo bate, 1 se há deriva (imprime o que está errado).
set -uo pipefail

REPO="${REPO:-/home/armando/armando-hermes-skills}"
PERFIL="${PERFIL:-/home/armando/.hermes/skills}"
falhas=0

erro() { echo "  ✗ $*"; falhas=$((falhas + 1)); }
ok()   { echo "  ✓ $*"; }

echo "== skills próprias: têm de ser symlink para o repo"
while IFS= read -r skill_md; do
    dir="$(dirname "$skill_md")"
    nome="$(basename "$dir")"
    alvo="$(readlink "$dir" || true)"
    if [ -z "$alvo" ]; then
        erro "$nome: cópia editável no perfil (devia ser symlink para $REPO)"
    else
        real="$(readlink -f "$dir")"
        repo_real="$(readlink -f "$REPO")"
        case "$real" in
            "$repo_real"/*) ok "$nome -> $real" ;;
            *) erro "$nome: symlink aponta para fora do repo ($real)" ;;
        esac
    fi
done < <(find "$PERFIL" -name SKILL.md -not -path '*/_*' \
         | xargs grep -l '^name:' 2>/dev/null \
         | while read -r f; do
               d="$(dirname "$f")"
               # só as nossas: as que existem também no repo
               n="$(basename "$d")"
               if [ -d "$REPO" ] && find "$REPO" -maxdepth 6 -type d -name "$n" \
                    -not -path '*/.git/*' | grep -q .; then echo "$f"; fi
           done)

echo
echo "== skills do repo que não estão instaladas (ok: o repo é biblioteca)"
while IFS= read -r d; do
    n="$(basename "$d")"
    # instalada = existe em qualquer profundidade do perfil
    if ! find "$PERFIL" -maxdepth 3 \( -type d -o -type l \) -name "$n" | grep -q .; then
        echo "  · $n (não instalada)"
    fi
done < <(find "$REPO" -name SKILL.md -not -path '*/.git/*' -maxdepth 6 \
         | xargs -r -n1 dirname | sort -u)

echo
echo "== frontmatter: name tem de bater com a pasta"
while IFS= read -r f; do
    d="$(basename "$(dirname "$f")")"
    n="$(sed -n 's/^name:[[:space:]]*//p' "$f" | head -1 | tr -d '\r"')"
    if [ "$n" != "$d" ]; then erro "$d: name no frontmatter é '$n'"; fi
done < <(find "$REPO" -name SKILL.md -not -path '*/.git/*' -maxdepth 6)

echo
if [ "$falhas" -eq 0 ]; then
    echo "OK — repo e perfil coerentes."
    exit 0
fi
echo "FALHA — $falhas problema(s). Edite no repo e rode de novo a instalação."
exit 1
