#!/usr/bin/env python3
"""Parser determinístico de ~/backend/TODO.md para o resumo matinal.

Regras:
- Somente leitura.
- Seção `## Em andamento`: lê apenas linhas que começam com `- [ ]`.
  Ignora `[x]`, `[ADIADO`, `[CONGELADO`, `[CONCLUÍDO`.
  Se houver data `[YYYY-MM-DD]` nos primeiros 80 chars, descarta itens mais
  antigos que `--dias` (padrão: 15 dias).
- Seção `## Agenda`: lê apenas linhas `- [ ]` com data marcada (`[YYYY-MM]` ou
  `[YYYY-MM-DD]`).
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import sys
from pathlib import Path

DEFAULT_TODO = Path.home() / "backend" / "TODO.md"
IGNORAR_RE = re.compile(r"\[(x|X|ADIADO|CONGELADO|CONCLU[IÍ]DO)", re.IGNORECASE)
DATA_ISO_RE = re.compile(r"\[(\d{4}-\d{2}-\d{2})\]")
AGENDA_DATA_RE = re.compile(r"\[(\d{4}-\d{2}(?:-\d{2})?)\]")
MAX_PALAVRAS = 12


def limpar_texto(linha: str) -> str:
    txt = re.sub(r"^-\s*\[\s*\]\s*", "", linha.strip())
    txt = re.sub(r"\*\*|\*|`|~~", "", txt)
    txt = re.sub(r"\s*\(arquivos:.*$", "", txt)
    txt = re.sub(r"\s+", " ", txt).strip()
    return txt


def resumir_palavras(texto: str, max_palavras: int = MAX_PALAVRAS) -> str:
    palavras = texto.split()
    if len(palavras) <= max_palavras:
        return texto
    return " ".join(palavras[:max_palavras]).rstrip(".,;:") + "…"


def parsear(path: Path, dias: int = 15, hoje: dt.date | None = None) -> dict:
    hoje = hoje or dt.date.today()
    corte = hoje - dt.timedelta(days=dias)
    secao = ""
    em_andamento: list[dict] = []
    descartadas_idade = 0
    descartadas_tag = 0
    agenda: list[dict] = []

    for raw in path.read_text(encoding="utf-8").splitlines():
        if raw.startswith("## "):
            secao = raw[3:].strip().lower()
            continue

        stripped = raw.lstrip()
        if not stripped.startswith("- [ ]"):
            continue

        prefixo = stripped[:100]
        if secao == "em andamento":
            if IGNORAR_RE.search(prefixo):
                descartadas_tag += 1
                continue
            m_data = DATA_ISO_RE.search(prefixo)
            if m_data:
                try:
                    item_data = dt.date.fromisoformat(m_data.group(1))
                except ValueError:
                    item_data = None
                if item_data and item_data < corte:
                    descartadas_idade += 1
                    continue
            em_andamento.append(
                {
                    "data": m_data.group(1) if m_data else None,
                    "resumo": resumir_palavras(limpar_texto(stripped)),
                }
            )
        elif secao == "agenda":
            m_ag = AGENDA_DATA_RE.search(prefixo)
            if not m_ag:
                continue
            texto = AGENDA_DATA_RE.sub("", limpar_texto(stripped), count=1).strip(" —-:")
            agenda.append(
                {
                    "data": m_ag.group(1),
                    "resumo": resumir_palavras(texto, max_palavras=16),
                }
            )

    return {
        "hoje": hoje.isoformat(),
        "corte": corte.isoformat(),
        "pendencias": em_andamento,
        "descartadas_idade": descartadas_idade,
        "descartadas_tag": descartadas_tag,
        "agenda": agenda,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Parser determinístico do TODO.md")
    parser.add_argument("--arquivo", type=Path, default=DEFAULT_TODO)
    parser.add_argument("--dias", type=int, default=15)
    parser.add_argument("--json", action="store_true", help="Saída em JSON")
    args = parser.parse_args()

    if not args.arquivo.exists():
        print(f"erro: arquivo não encontrado: {args.arquivo}")
        return 1

    res = parsear(args.arquivo, dias=args.dias)
    if args.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 0

    if not res["pendencias"]:
        print("Pendências: nenhuma")
    else:
        partes = [f"{i}) {p['resumo']}" for i, p in enumerate(res["pendencias"][:3], 1)]
        print(f"Pendências: {' '.join(partes)}")

    if not res["agenda"]:
        print("Agenda: nenhuma")
    else:
        partes_ag = [f"{a['data']} — {a['resumo']}" for a in res["agenda"][:3]]
        print(f"Agenda: {' | '.join(partes_ag)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
