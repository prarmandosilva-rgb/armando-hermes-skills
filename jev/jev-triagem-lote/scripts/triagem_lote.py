#!/usr/bin/env python3
"""Triagem e classificação em lote: Jev (decisor rápido) + executor_free (freellmapi/auto)."""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime
from pathlib import Path

JEV_BIN = Path.home() / ".hermes" / "bin" / "jev"
HERMES_CONFIG = Path.home() / ".hermes" / "config.yaml"
OPENCODE_CONFIG = Path.home() / ".config" / "opencode" / "opencode.json"
DEFAULT_VAULT = Path("/home/armando/vault-labmaker")
INDEXAR_SCRIPT = Path("/home/armando/labmaker/vault/indexar.sh")
SCRATCH_DIR = Path.home() / ".hermes" / "cache" / "scratch"
FREELLM_URL = "http://127.0.0.1:3001/v1/chat/completions"
FREELLM_MODEL = "auto"

PROFILES: dict[str, dict] = {
    "obsidian": {
        "default_min_rel": 5.0,
        "score_id": "relevancia",
        "questions": [
            {
                "id": "categoria",
                "type": "choice",
                "instructions": "Classifique a categoria principal desta nota ou item.",
                "criteria": {
                    "fonte": "Fonte oficial, norma, parecer ou referência externa (ex: BNCC)",
                    "decisao": "Decisão de arquitetura, pedagogia ou produto com motivo",
                    "componente": "Especificação de componente maker, peça ou currículo",
                    "operacao": "Procedimento operacional, deploy, infra ou runbook",
                    "pesquisa": "Item de pesquisa, artigo ou anotação de inbox",
                    "outro": "Índice, MOC, README ou outro tipo",
                },
            },
            {
                "id": "relevancia",
                "type": "score",
                "instructions": "Qual a relevância prática deste item para o LabMaker?",
                "criteria": [
                    "0-2 (baixa/ruído)",
                    "3-5 (média/apoio)",
                    "6-8 (alta/útil)",
                    "9-10 (crítica/estrutural)",
                ],
            },
            {
                "id": "acao",
                "type": "choice",
                "instructions": (
                    "Com base nos metadados (se já tem tags YAML e resumo) e no conteúdo, "
                    "qual ação é necessária?"
                ),
                "criteria": {
                    "ignorar": "Já está bem organizada com tags adequadas ou é índice/README sem necessidade de edição",
                    "taggear": "Conteúdo bom, mas faltam tags YAML ou precisam ser enriquecidas",
                    "resumir_e_taggear": "Precisa de resumo curto e tags YAML para triagem/indexação",
                    "revisar_humano": "Nota sensível, ambígua ou incompleta que exige revisão humana",
                },
            },
        ],
    },
    "pesquisa": {
        "default_min_rel": 5.0,
        "score_id": "aderencia",
        "questions": [
            {
                "id": "categoria",
                "type": "choice",
                "instructions": "Classifique a categoria deste item de pesquisa de preços/contatos.",
                "criteria": {
                    "clinica_exame": "Clínica médica, laboratório de exames ou consulta de saúde",
                    "farmacia": "Farmácia, drogaria, medicamento ou manipulação",
                    "fornecedor_maker": "Fornecedor de materiais maker, eletrônica, corte laser, impressão 3D ou ferramentas",
                    "irrelevante": "Anúncio genérico, spam, notícia sem contato/preço, conteúdo fora de escopo",
                },
            },
            {
                "id": "aderencia",
                "type": "score",
                "instructions": "Qual a aderência e utilidade prática deste item (tem produto/serviço, preço ou contato)?",
                "criteria": [
                    "0-2 (ruído/irrelevante)",
                    "3-5 (incompleto/vago)",
                    "6-8 (útil com dados)",
                    "9-10 (completo: preço e contato)",
                ],
            },
            {
                "id": "acao",
                "type": "choice",
                "instructions": "Este item deve ser descartado ou enviado para extração estruturada?",
                "criteria": {
                    "descartar": "Irrelevante, spam ou sem informação útil de fornecedor/preço/contato",
                    "extrair": "Contém dados úteis de clínica, farmácia ou fornecedor maker para extração em JSON",
                },
            },
        ],
    },
    "logs": {
        "default_min_rel": 7.0,
        "score_id": "severidade",
        "questions": [
            {
                "id": "componente",
                "type": "choice",
                "instructions": "Qual componente do LabMaker originou este log?",
                "criteria": {
                    "api": "Backend FastAPI/Python, endpoints, workers ou autenticação",
                    "frontend": "Frontend React/Vite, UI, Nginx ou assets estáticos",
                    "banco": "PostgreSQL, migrations, queries, pool ou conexões",
                    "rede": "Túnel Cloudflare, DNS, proxy reverso, timeout HTTP ou TLS",
                    "ruido": "Healthcheck normal, GET 200 rotineiro, boot informativo ou métrica sem erro",
                },
            },
            {
                "id": "severidade",
                "type": "score",
                "instructions": "Qual a severidade operacional deste evento de log?",
                "criteria": [
                    "0-2 (ruído/info normal)",
                    "3-5 (aviso menor/recuperável)",
                    "6-8 (erro relevante/degradação)",
                    "9-10 (crítico/indisponibilidade)",
                ],
            },
            {
                "id": "acao",
                "type": "choice",
                "instructions": "Este log é ruído/normal ou exige diagnóstico técnico?",
                "criteria": {
                    "ignorar": "Log informativo, healthcheck 200 ou evento esperado sem impacto",
                    "diagnosticar": "Erro real, exceção, timeout ou falha recorrente que exige diagnóstico",
                },
            },
        ],
    },
}


def load_freellm_key() -> str:
    env_key = os.environ.get("FREELLMAPI_API_KEY", "").strip()
    if env_key:
        return env_key

    if OPENCODE_CONFIG.exists():
        try:
            data = json.loads(OPENCODE_CONFIG.read_text(encoding="utf-8"))
            prov = data.get("provider", {}).get("freellmapi", {})
            key = prov.get("options", {}).get("apiKey") or prov.get("apiKey") or ""
            if key and not str(key).startswith("{env:"):
                return str(key).strip()
        except Exception:
            pass

    if HERMES_CONFIG.exists():
        text = HERMES_CONFIG.read_text(encoding="utf-8")
        m = re.search(
            r"name:\s*freellmapi\b.*?api_key:\s*['\"]?([^\s'\"]+)['\"]?",
            text,
            re.DOTALL,
        )
        if m:
            return m.group(1).strip()

    raise RuntimeError("API key do freellmapi não encontrada em opencode.json nem config.yaml")


def parse_frontmatter(text: str) -> tuple[dict[str, str], str]:
    if not text.startswith("---\n"):
        return {}, text
    end = text.find("\n---\n", 4)
    if end == -1:
        return {}, text
    raw_fm = text[4:end]
    body = text[end + 5 :]
    meta: dict[str, str] = {}
    for line in raw_fm.splitlines():
        if ":" in line and not line.startswith(" "):
            k, v = line.split(":", 1)
            meta[k.strip()] = v.strip()
    return meta, body


def _extract_jsonl_text(row: dict) -> str:
    for key in ("content", "state", "message", "log", "text", "raw"):
        val = row.get(key)
        if val is not None and str(val).strip():
            title = str(row.get("title") or "").strip()
            body = str(val).strip()
            return f"{title}\n{body}".strip() if title and title not in body else body
    return json.dumps(row, ensure_ascii=False)


def load_items(source: Path, limit: int) -> list[dict]:
    items: list[dict] = []
    if source.is_dir():
        md_files = sorted(
            p
            for p in source.rglob("*.md")
            if not any(part.startswith(".") for part in p.relative_to(source).parts)
        )
        for p in md_files[:limit]:
            text = p.read_text(encoding="utf-8", errors="replace")
            meta, body = parse_frontmatter(text)
            rel_path = str(p.relative_to(source))
            items.append(
                {
                    "id": rel_path,
                    "path": str(p),
                    "kind": "markdown",
                    "has_frontmatter": bool(meta),
                    "existing_tags": meta.get("tags", ""),
                    "lines": len(text.splitlines()),
                    "snippet": body.strip()[:1400],
                    "raw_text": text,
                }
            )
    elif source.is_file() and source.suffix == ".jsonl":
        for idx, line in enumerate(source.read_text(encoding="utf-8").splitlines()):
            if not line.strip():
                continue
            if len(items) >= limit:
                break
            row = json.loads(line)
            raw_text = _extract_jsonl_text(row)
            items.append(
                {
                    "id": str(row.get("id") or f"item-{idx + 1}"),
                    "path": None,
                    "kind": "jsonl",
                    "has_frontmatter": False,
                    "existing_tags": ", ".join(row.get("tags", [])) if isinstance(row.get("tags"), list) else "",
                    "lines": len(raw_text.splitlines()),
                    "snippet": raw_text[:1400],
                    "raw_text": raw_text,
                    "extra": {k: v for k, v in row.items() if k not in ("id", "content", "state", "tags")},
                }
            )
    else:
        raise FileNotFoundError(f"Fonte inválida: {source}")
    return items


def build_jev_state(item: dict, perfil: str) -> str:
    if perfil == "obsidian":
        return (
            f"Arquivo/ID: {item['id']}\n"
            f"Tem frontmatter YAML: {'sim' if item['has_frontmatter'] else 'não'}\n"
            f"Tags atuais: {item['existing_tags'] or 'nenhuma'}\n"
            f"Linhas: {item['lines']}\n"
            f"Conteúdo:\n{item['snippet']}"
        )
    if perfil == "pesquisa":
        extra = item.get("extra") or {}
        fonte = extra.get("source") or extra.get("origem") or ""
        prefix = f"Origem: {fonte}\n" if fonte else ""
        return f"ID: {item['id']}\n{prefix}Texto bruto:\n{item['snippet']}"
    extra = item.get("extra") or {}
    container = extra.get("container") or extra.get("service") or ""
    prefix = f"Contêiner/Serviço: {container}\n" if container else ""
    return f"ID: {item['id']}\n{prefix}Evento de log:\n{item['snippet']}"


def ask_jev(item: dict, perfil: str) -> dict:
    cfg = PROFILES[perfil]
    state = build_jev_state(item, perfil)
    payload = json.dumps({"state": state, "questions": cfg["questions"]}, ensure_ascii=False)
    proc = subprocess.run(
        [str(JEV_BIN), "ask"],
        input=payload,
        text=True,
        capture_output=True,
        timeout=30,
    )
    if proc.returncode != 0:
        raise RuntimeError(f"jev ask falhou ({proc.returncode}): {proc.stderr or proc.stdout}")
    data = json.loads(proc.stdout)
    answers = data["answers"]

    score_id = cfg["score_id"]
    raw_score = float(answers[score_id]["score"])  # 0.0 .. 3.0
    score_0_10 = round((raw_score / 3.0) * 10.0, 1)

    base = {
        score_id: score_0_10,
        "acao": answers["acao"]["choice"],
        "acao_conf": round(float(answers["acao"].get("confidence", 0.0)), 2),
        "jev_cost_usd": float(data.get("usage", {}).get("cost", 0.0)),
        "jev_latency_ms": int(data.get("latency_ms", 0)),
    }
    if perfil == "logs":
        base["componente"] = answers["componente"]["choice"]
        base["componente_conf"] = round(float(answers["componente"].get("confidence", 0.0)), 2)
    else:
        base["categoria"] = answers["categoria"]["choice"]
        base["categoria_conf"] = round(float(answers["categoria"].get("confidence", 0.0)), 2)
    return base


def should_call_llm(triage: dict, perfil: str, min_rel: float) -> bool:
    if perfil == "obsidian":
        return triage["acao"] in ("taggear", "resumir_e_taggear") and triage["relevancia"] >= min_rel
    if perfil == "pesquisa":
        return (
            triage["acao"] == "extrair"
            and triage["categoria"] != "irrelevante"
            and triage["aderencia"] >= min_rel
        )
    if perfil == "logs":
        return (
            triage["severidade"] >= min_rel
            and triage["componente"] != "ruido"
            and triage["acao"] == "diagnosticar"
        )
    return False


def build_llm_prompt(item: dict, triage: dict, perfil: str) -> str:
    if perfil == "obsidian":
        return (
            "Você é um assistente de organização do cofre Obsidian LabMaker.\n"
            f"Arquivo: {item['id']}\n"
            f"Categoria (Jev): {triage['categoria']}\n"
            f"Ação solicitada: {triage['acao']}\n"
            f"Tags atuais: {item['existing_tags'] or 'nenhuma'}\n\n"
            "Responda APENAS um JSON válido com as chaves:\n"
            '- "tags": lista de 3 a 5 tags curtas em português, minúsculas, sem #, usando hífen.\n'
            '- "resumo": string com resumo objetivo em até 2 frases (ou string vazia se acao == "taggear").\n\n'
            f"Conteúdo:\n{item['snippet']}"
        )
    if perfil == "pesquisa":
        return (
            "Você é um extrator estruturado de dados comerciais e de saúde.\n"
            f"ID: {item['id']}\n"
            f"Categoria (Jev): {triage['categoria']}\n\n"
            "Extraia os dados do texto abaixo e responda APENAS um JSON válido com exatamente estas chaves "
            "(use null se a informação não existir no texto):\n"
            '- "nome": nome da clínica, farmácia ou fornecedor\n'
            '- "item_servico": exame, medicamento, serviço ou material principal\n'
            '- "preco": valor/faixa de preço exatamente como informado ou null\n'
            '- "contato_whatsapp": telefone/WhatsApp/site ou null\n'
            '- "endereco": endereço/bairro/cidade ou null\n\n'
            f"Texto:\n{item['snippet']}"
        )
    return (
        "Você é um engenheiro SRE analisando logs de contêineres do LabMaker.\n"
        f"ID: {item['id']}\n"
        f"Componente (Jev): {triage['componente']}\n"
        f"Severidade (Jev): {triage['severidade']}/10\n\n"
        "Responda APENAS um JSON válido com exatamente estas chaves:\n"
        '- "diagnostico": resumo objetivo da causa provável em até 2 frases.\n'
        '- "impacto": um dentre "baixo", "medio", "alto", "critico".\n'
        '- "proxima_acao": 1 passo prático e imediato de verificação ou mitigação.\n\n'
        f"Log:\n{item['snippet']}"
    )


def parse_llm_output(parsed: dict, perfil: str) -> dict:
    if perfil == "obsidian":
        tags = [str(t).strip().lstrip("#").lower() for t in parsed.get("tags", []) if str(t).strip()]
        resumo = str(parsed.get("resumo", "")).strip()
        return {
            "suggested_tags": tags[:6],
            "suggested_resumo": resumo,
        }
    if perfil == "pesquisa":
        def _clean(val) -> str | None:
            if val is None:
                return None
            s = str(val).strip()
            return s if s and s.lower() not in ("null", "none", "n/a", "não informado") else None

        return {
            "nome": _clean(parsed.get("nome")),
            "item_servico": _clean(parsed.get("item_servico")),
            "preco": _clean(parsed.get("preco")),
            "contato_whatsapp": _clean(parsed.get("contato_whatsapp")),
            "endereco": _clean(parsed.get("endereco")),
        }
    impacto = str(parsed.get("impacto", "medio")).strip().lower()
    if impacto not in ("baixo", "medio", "alto", "critico"):
        impacto = "medio"
    return {
        "diagnostico": str(parsed.get("diagnostico", "")).strip(),
        "impacto": impacto,
        "proxima_acao": str(parsed.get("proxima_acao", "")).strip(),
    }


def call_executor_free(item: dict, triage: dict, api_key: str, perfil: str) -> dict:
    prompt = build_llm_prompt(item, triage, perfil)
    body = json.dumps(
        {
            "model": FREELLM_MODEL,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0.2,
            "max_tokens": 1500,
        }
    ).encode("utf-8")

    last_exc: Exception | None = None
    for attempt in range(1, 3):  # até 2 tentativas x 35s
        req = urllib.request.Request(
            FREELLM_URL,
            data=body,
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {api_key}",
            },
            method="POST",
        )
        t0 = time.monotonic()
        try:
            with urllib.request.urlopen(req, timeout=35) as resp:
                raw = json.loads(resp.read().decode("utf-8"))
            latency_ms = int((time.monotonic() - t0) * 1000)
            msg = raw["choices"][0]["message"]
            content = (msg.get("content") or "").strip()
            if not content:
                raise ValueError(
                    f"Resposta vazia do modelo {raw.get('model')} (finish_reason={raw['choices'][0].get('finish_reason')})"
                )
            m = re.search(r"\{.*\}", content, re.DOTALL)
            parsed = json.loads(m.group(0) if m else content)
            result = parse_llm_output(parsed, perfil)
            result.update(
                {
                    "llm_latency_ms": latency_ms,
                    "llm_model": raw.get("model", FREELLM_MODEL),
                    "routed_via": raw.get("_routed_via"),
                    "attempts": attempt,
                }
            )
            return result
        except (TimeoutError, json.JSONDecodeError, ValueError, urllib.error.URLError) as exc:
            last_exc = exc
            if attempt == 2:
                raise
    raise last_exc or RuntimeError("Falha inesperada em call_executor_free")


def apply_to_markdown(item: dict, suggestion: dict, backup_dir: Path, source_root: Path) -> bool:
    if item["kind"] != "markdown" or not item["path"]:
        return False
    target = Path(item["path"])
    rel = target.relative_to(source_root)
    bkp_target = backup_dir / rel
    bkp_target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(target, bkp_target)

    text = item["raw_text"]
    tags_yaml = "[" + ", ".join(suggestion["suggested_tags"]) + "]"
    meta, body = parse_frontmatter(text)

    if meta:
        lines = text.splitlines()
        end_idx = next((i for i in range(1, len(lines)) if lines[i].strip() == "---"), -1)
        if end_idx != -1:
            fm_lines = lines[1:end_idx]
            replaced = False
            for i, ln in enumerate(fm_lines):
                if ln.startswith("tags:"):
                    fm_lines[i] = f"tags: {tags_yaml}"
                    replaced = True
                    break
            if not replaced:
                fm_lines.append(f"tags: {tags_yaml}")
            new_text = "\n".join(["---", *fm_lines, "---", *lines[end_idx + 1 :]]) + "\n"
        else:
            new_text = text
    else:
        today = datetime.now().strftime("%Y-%m-%d")
        fm = f"---\ntipo: nota\ndata: {today}\ntags: {tags_yaml}\n---\n\n"
        new_text = fm + body.lstrip()

    resumo = suggestion.get("suggested_resumo", "").strip()
    if resumo and "## Resumo (triagem)" not in new_text:
        new_text = new_text.rstrip() + f"\n\n## Resumo (triagem)\n{resumo}\n"

    target.write_text(new_text, encoding="utf-8")
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description="Triagem em lote: Jev + executor_free")
    parser.add_argument(
        "--perfil",
        choices=list(PROFILES.keys()),
        default="obsidian",
        help="Perfil de triagem: obsidian (padrão), pesquisa ou logs",
    )
    parser.add_argument("--source", type=Path, default=DEFAULT_VAULT)
    parser.add_argument("--limit", type=int, default=5)
    parser.add_argument(
        "--min-rel",
        type=float,
        default=None,
        help="Score mínimo 0-10 para acionar executor_free (padrão: 5.0 obsidian/pesquisa, 7.0 logs)",
    )
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--dry-run", action="store_true", default=True)
    mode.add_argument("--apply", action="store_true")
    parser.add_argument("--reindex", action="store_true", help="Roda indexar.sh após --apply")
    parser.add_argument("--out", type=Path, default=None)
    args = parser.parse_args()

    perfil = args.perfil
    min_rel = args.min_rel if args.min_rel is not None else PROFILES[perfil]["default_min_rel"]
    is_apply = bool(args.apply) and perfil == "obsidian"

    items = load_items(args.source, args.limit)
    if not items:
        print("Nenhum item encontrado.")
        return 0

    api_key = load_freellm_key()
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    out_path = args.out or (SCRATCH_DIR / f"triagem_{ts}.json")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    backup_dir = args.source / ".backups" / ts

    results = []
    changed_count = 0
    llm_calls = 0
    total_jev_cost = 0.0

    for item in items:
        triage = ask_jev(item, perfil)
        total_jev_cost += triage["jev_cost_usd"]
        needs_llm = should_call_llm(triage, perfil, min_rel)
        suggestion = None
        llm_error = None
        applied = False

        if needs_llm:
            try:
                suggestion = call_executor_free(item, triage, api_key, perfil)
                llm_calls += 1
                if is_apply:
                    applied = apply_to_markdown(item, suggestion, backup_dir, args.source)
                    if applied:
                        changed_count += 1
            except Exception as exc:
                llm_error = str(exc)

        results.append(
            {
                "id": item["id"],
                "existing_tags": item["existing_tags"],
                "jev": triage,
                "executor_free_called": needs_llm,
                "suggestion": suggestion,
                "llm_error": llm_error,
                "applied": applied,
            }
        )

    reindexed = False
    if is_apply and args.reindex and changed_count > 0 and INDEXAR_SCRIPT.exists():
        proc = subprocess.run([str(INDEXAR_SCRIPT)], text=True, capture_output=True)
        reindexed = proc.returncode == 0

    report = {
        "timestamp": ts,
        "perfil": perfil,
        "mode": "apply" if is_apply else "dry-run",
        "source": str(args.source),
        "total_items": len(results),
        "executor_free_calls": llm_calls,
        "changed_files": changed_count,
        "reindexed": reindexed,
        "total_jev_cost_usd": round(total_jev_cost, 6),
        "results": results,
    }
    out_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"REPORT_PATH={out_path}")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
