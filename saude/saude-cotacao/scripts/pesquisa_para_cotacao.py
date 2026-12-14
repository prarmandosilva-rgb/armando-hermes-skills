#!/usr/bin/env python3
"""Converte relatório do triagem_lote (--perfil pesquisa) em payload para POST /cotacoes (saude-cotacao)."""

from __future__ import annotations

import argparse
import json
import re
import sys
import urllib.request
from pathlib import Path
from typing import Any

DEFAULT_API_URL = "http://127.0.0.1:8787/cotacoes"


def extrair_celular_br_valido(raw: Any) -> tuple[str | None, str | None]:
    """Normaliza telefone para 55 + DDD + dígitos (12 ou 13 dígitos, celular/WhatsApp)."""
    if not raw or not isinstance(raw, str):
        return None, "sem telefone"

    candidatos = re.split(r"[/|;,]+", raw)
    ultimo_motivo = "formato inválido"

    for cand in candidatos:
        digits = re.sub(r"\D", "", cand)
        if not digits:
            continue
        # Remove zero à esquerda do DDD, se houver (ex: 047...)
        if len(digits) in (11, 12) and digits.startswith("0"):
            digits = digits[1:]
        if len(digits) in (10, 11):
            digits = "55" + digits

        if not digits.startswith("55") or len(digits) not in (12, 13):
            ultimo_motivo = f"tamanho inválido ({len(digits)} dígitos: {digits})"
            continue

        local = digits[4:]  # após 55 + DDD(2)
        if len(local) == 9 and local.startswith("9"):
            return digits, None
        if len(local) == 8 and local[0] in ("6", "7", "8", "9"):
            return digits, None

        ultimo_motivo = f"telefone fixo ({digits})"

    return None, ultimo_motivo


def build_payload(
    report_path: Path,
    titulo: str,
    mensagem: str,
    categoria: str | None = None,
    cidade: str | None = None,
) -> tuple[dict[str, Any], list[dict[str, str]]]:
    data = json.loads(report_path.read_text(encoding="utf-8"))
    fornecedores: list[dict[str, Any]] = []
    descartados: list[dict[str, str]] = []
    vistos: set[str] = set()

    for r in data.get("results", []):
        sug = r.get("suggestion")
        if not sug:
            continue
        cat_item = r.get("jev", {}).get("categoria")
        if categoria and cat_item != categoria:
            continue

        nome = (sug.get("nome") or r.get("id") or "").strip()
        raw_tel = sug.get("contato_whatsapp")
        tel, motivo = extrair_celular_br_valido(raw_tel)
        if not tel:
            descartados.append({"id": r.get("id", "?"), "nome": nome, "motivo": motivo or "inválido"})
            continue
        if tel in vistos:
            descartados.append({"id": r.get("id", "?"), "nome": nome, "motivo": f"duplicado ({tel})"})
            continue
        vistos.add(tel)

        item: dict[str, Any] = {
            "nome": nome,
            "telefone": tel,
            "fonte": f"jev-triagem-lote:{r.get('id', '')}",
        }
        if cidade:
            item["cidade"] = cidade
        fornecedores.append(item)

    payload = {
        "titulo": titulo,
        "mensagem": mensagem,
        "fornecedores": fornecedores,
    }
    return payload, descartados


def main() -> int:
    parser = argparse.ArgumentParser(description="Converte relatório triagem_lote (--perfil pesquisa) para /cotacoes")
    parser.add_argument("--report", required=True, help="Caminho do JSON gerado pelo triagem_lote.py")
    parser.add_argument("--titulo", default="Cotação Saúde", help="Título da cotação")
    parser.add_argument(
        "--mensagem",
        default="Olá! Gostaria de verificar disponibilidade, valor e horários para agendamento/atendimento.",
        help="Mensagem a enviar via WhatsApp",
    )
    parser.add_argument("--categoria", default=None, help="Filtrar categoria Jev (ex: clinica_exame, farmacia)")
    parser.add_argument("--cidade", default=None, help="Cidade opcional para registrar nos fornecedores")
    parser.add_argument("--api-url", default=DEFAULT_API_URL, help="URL do endpoint POST /cotacoes")
    parser.add_argument("--send", action="store_true", help="Envia o POST após exibir o preview (padrão: somente preview)")
    args = parser.parse_args()

    payload, descartados = build_payload(
        report_path=Path(args.report),
        titulo=args.titulo,
        mensagem=args.mensagem,
        categoria=args.categoria,
        cidade=args.cidade,
    )

    print("=== PREVIEW PAYLOAD POST /cotacoes ===")
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    print(f"\nResumo: {len(payload['fornecedores'])} válido(s), {len(descartados)} descartado(s).")
    if descartados:
        print("Descartados:")
        for d in descartados:
            print(f"  - {d['nome']} ({d['id']}): {d['motivo']}")

    if not args.send:
        print("\nModo preview: nenhuma requisição enviada. Use --send após confirmação.")
        return 0

    if not payload["fornecedores"]:
        print("ERRO: nenhum fornecedor com WhatsApp/celular válido para enviar.", file=sys.stderr)
        return 1

    req = urllib.request.Request(
        args.api_url,
        data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=15) as resp:
        body = resp.read().decode("utf-8")
    print("\n=== RESPOSTA API ===")
    print(body)
    return 0


if __name__ == "__main__":
    sys.exit(main())
