#!/usr/bin/env python3
"""Orquestrador enxuto em grafo (maquina de estados) para linha de worktree.

Python nativo (stdlib pura, zero dependencias externas).
Controla transicoes explicitas, trava max_retries, isola o contexto de cada no
e grava state.json + events.jsonl (append-only) por execucao.

Fluxo:
  briefing -> executor -> qa_gate --(aprovado)--> revisor --(aprovado)--> relatorio
                 ^           |                       |
                 |           +--(falhou < max)-------+
                 +-------------(reprovou < max)------+
                             |                       |
                             +--(estourou max)-------+--> escalar
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from typing import Any

DEFAULT_RUNS_DIR = Path(os.environ.get("GRAFO_RUNS_DIR", "/home/armando/labmaker/runs"))
DEFAULT_QA_SCRIPT = Path(os.environ.get("GRAFO_QA_SCRIPT", "/home/armando/backend/tools/qa.sh"))
DEFAULT_QA_TIMEOUT = int(os.environ.get("GRAFO_QA_TIMEOUT", "300"))
RUN_ID_RE = re.compile(r"^[a-zA-Z0-9_-]{1,64}$")

TERMINAL_NODES = {"relatorio", "escalar"}

# Tabela explicita de transicoes permitidas (de -> conjunto de destinos validos)
ALLOWED_TRANSITIONS: dict[str, set[str]] = {
    "briefing": {"executor", "escalar"},
    "executor": {"qa_gate"},
    "qa_gate": {"revisor", "executor", "escalar"},
    "revisor": {"relatorio", "executor", "escalar"},
    "relatorio": set(),
    "escalar": set(),
}


def now_iso() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


def sanitize_slug(text: str) -> str:
    slug = re.sub(r"[^a-zA-Z0-9_-]+", "-", text.strip()).strip("-").lower()
    return slug[:40] or "run"


def make_run_id(worktree: Path) -> str:
    ts = datetime.now().astimezone().strftime("%Y%m%d-%H%M%S")
    return f"{ts}-{sanitize_slug(worktree.name)}"


def validate_run_id(run_id: str) -> str:
    if not RUN_ID_RE.fullmatch(run_id):
        emit(
            {
                "erro": (
                    f"run_id invalido: {run_id!r} "
                    "(use apenas [a-zA-Z0-9_-], de 1 a 64 caracteres)"
                )
            },
            exit_code=1,
        )
    return run_id


def run_dir(runs_dir: Path, run_id: str) -> Path:
    validate_run_id(run_id)
    base = runs_dir.resolve()
    target = (base / run_id).resolve()
    if target.parent != base:
        emit({"erro": f"run_id fora de runs_dir: {run_id!r}"}, exit_code=1)
    return target


def state_path(runs_dir: Path, run_id: str) -> Path:
    return run_dir(runs_dir, run_id) / "state.json"


def events_path(runs_dir: Path, run_id: str) -> Path:
    return run_dir(runs_dir, run_id) / "events.jsonl"


def load_state(runs_dir: Path, run_id: str) -> dict[str, Any]:
    path = state_path(runs_dir, run_id)
    if not path.is_file():
        emit({"erro": f"run nao encontrado: {run_id} ({path})"}, exit_code=1)
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except Exception as exc:
        emit({"erro": f"state.json corrompido em {path}: {exc}"}, exit_code=1)
    if not isinstance(data, dict):
        emit({"erro": f"state.json invalido em {path}: esperado objeto JSON"}, exit_code=1)
    return data


def save_state(runs_dir: Path, state: dict[str, Any]) -> None:
    rdir = run_dir(runs_dir, state["run_id"])
    rdir.mkdir(parents=True, exist_ok=True)
    target = rdir / "state.json"
    tmp = rdir / "state.json.tmp"
    tmp.write_text(json.dumps(state, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    tmp.replace(target)


def append_event(
    runs_dir: Path,
    run_id: str,
    de: str | None,
    para: str,
    motivo: str,
    detalhe: dict[str, Any] | None = None,
) -> None:
    rdir = run_dir(runs_dir, run_id)
    rdir.mkdir(parents=True, exist_ok=True)
    event = {
        "ts": now_iso(),
        "run_id": run_id,
        "de": de,
        "para": para,
        "motivo": motivo,
        "detalhe": detalhe or {},
    }
    with events_path(runs_dir, run_id).open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(event, ensure_ascii=False) + "\n")


def transition(
    runs_dir: Path,
    state: dict[str, Any],
    destino: str,
    motivo: str,
    detalhe: dict[str, Any] | None = None,
) -> None:
    origem = state["no_atual"]
    permitidos = ALLOWED_TRANSITIONS.get(origem, set())
    if destino not in permitidos:
        raise SystemExit(
            f"erro: transicao invalida {origem!r} -> {destino!r} (permitidas: {sorted(permitidos)})"
        )
    state["no_atual"] = destino
    state["atualizado_em"] = now_iso()
    if destino == "relatorio":
        state["status"] = "concluido"
    elif destino == "escalar":
        state["status"] = "escalado"
    else:
        state["status"] = "em_andamento"
    save_state(runs_dir, state)
    append_event(runs_dir, state["run_id"], origem, destino, motivo, detalhe)


def load_criterios_slice(criterios_path: str | None) -> dict[str, Any]:
    if not criterios_path:
        return {}
    p = Path(criterios_path)
    if not p.is_file():
        return {}
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        return {}
    if not isinstance(data, dict):
        return {}
    # Mantem apenas chaves objetivas para nao inflar contexto do executor.
    keys = ("resumo", "objetivo", "arquivos_permitidos", "criterios")
    return {k: data[k] for k in keys if k in data}


def context_slice(state: dict[str, Any]) -> dict[str, Any]:
    no = state["no_atual"]
    base = {
        "run_id": state["run_id"],
        "no_atual": no,
        "status": state["status"],
        "worktree": state["worktree"],
    }
    if no == "executor":
        return {
            **base,
            "tentativas_qa": state["tentativas_qa"],
            "tentativas_rev": state["tentativas_rev"],
            "criterios": load_criterios_slice(state.get("criterios")),
            "ultimas_falhas": state["ultimas_falhas"],
        }
    if no == "qa_gate":
        return {
            **base,
            "criterios": state.get("criterios"),
            "tentativas_qa": state["tentativas_qa"],
            "max_retries_qa": state["max_retries_qa"],
        }
    if no == "revisor":
        return {
            **base,
            "criterios": load_criterios_slice(state.get("criterios")),
            "tentativas_rev": state["tentativas_rev"],
            "max_retries_rev": state["max_retries_rev"],
            "ultimo_qa_ok": state.get("ultimo_qa_ok", []),
            "ultimo_qa_avisos": state.get("ultimo_qa_avisos", []),
        }
    return {
        **base,
        "metricas": compute_metrics(state),
        "ultimas_falhas": state["ultimas_falhas"],
    }


def compute_metrics(state: dict[str, Any]) -> dict[str, Any]:
    duracao_s: int | None = None
    try:
        criado = datetime.fromisoformat(state["criado_em"])
        atualizado = datetime.fromisoformat(state["atualizado_em"])
        duracao_s = max(0, int((atualizado - criado).total_seconds()))
    except Exception:
        duracao_s = None
    aprovado_primeira = (
        state.get("status") == "concluido"
        and state.get("tentativas_qa") == 1
        and state.get("tentativas_rev") == 1
    )
    return {
        "aprovado_primeira_passada": aprovado_primeira,
        "tentativas_qa": state.get("tentativas_qa", 0),
        "tentativas_rev": state.get("tentativas_rev", 0),
        "revisor_chamadas_evitadas": state.get("revisor_chamadas_evitadas", 0),
        "duracao_segundos": duracao_s,
    }


def emit(payload: dict[str, Any], exit_code: int = 0) -> None:
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    raise SystemExit(exit_code)


def cmd_iniciar(args: argparse.Namespace) -> None:
    runs_dir = Path(args.runs_dir)
    wt = Path(args.worktree).expanduser().resolve()
    if not (wt / ".git").exists():
        emit({"erro": f"worktree invalido (sem .git): {wt}"}, exit_code=1)

    criterios_str: str | None = None
    if args.criterios:
        crit = Path(args.criterios).expanduser().resolve()
        if not crit.is_file():
            emit({"erro": f"arquivo de criterios nao encontrado: {crit}"}, exit_code=1)
        try:
            json.loads(crit.read_text(encoding="utf-8"))
        except Exception as exc:
            emit({"erro": f"criterios.json invalido: {exc}"}, exit_code=1)
        criterios_str = str(crit)

    if args.max_retries_qa < 1:
        emit({"erro": f"max_retries_qa deve ser >= 1 (recebido: {args.max_retries_qa})"}, exit_code=1)
    if args.max_retries_rev < 1:
        emit({"erro": f"max_retries_rev deve ser >= 1 (recebido: {args.max_retries_rev})"}, exit_code=1)

    run_id = validate_run_id(args.run_id) if args.run_id else make_run_id(wt)
    if state_path(runs_dir, run_id).exists():
        emit({"erro": f"run_id ja existe: {run_id}"}, exit_code=1)

    ts = now_iso()
    state: dict[str, Any] = {
        "run_id": run_id,
        "worktree": str(wt),
        "criterios": criterios_str,
        "no_atual": "briefing",
        "status": "em_andamento",
        "tentativas_qa": 0,
        "tentativas_rev": 0,
        "max_retries_qa": args.max_retries_qa,
        "max_retries_rev": args.max_retries_rev,
        "modelo_executor": None,
        "modelo_revisor": None,
        "ultimo_qa_ok": [],
        "ultimo_qa_avisos": [],
        "ultimas_falhas": [],
        "revisor_chamadas_evitadas": 0,
        "criado_em": ts,
        "atualizado_em": ts,
    }
    save_state(runs_dir, state)
    append_event(
        runs_dir,
        run_id,
        None,
        "briefing",
        "run_iniciado",
        {"worktree": str(wt), "criterios": criterios_str},
    )
    transition(runs_dir, state, "executor", "briefing_validado")
    emit({"ok": True, "state": state, "contexto_proximo_no": context_slice(state)})


def cmd_executor_ok(args: argparse.Namespace) -> None:
    runs_dir = Path(args.runs_dir)
    state = load_state(runs_dir, args.run_id)
    if state["no_atual"] != "executor":
        emit(
            {"erro": f"run {args.run_id} esta em {state['no_atual']!r}, esperado 'executor'"},
            exit_code=1,
        )
    if args.modelo:
        state["modelo_executor"] = args.modelo
    transition(
        runs_dir,
        state,
        "qa_gate",
        "executor_concluiu",
        {"modelo": state.get("modelo_executor"), "nota": args.nota or ""},
    )
    emit({"ok": True, "state": state, "contexto_proximo_no": context_slice(state)})


def parse_qa_json(stdout: str, returncode: int) -> dict[str, Any]:
    bruto = stdout.strip()
    if bruto:
        try:
            parsed = json.loads(bruto)
            if isinstance(parsed, dict) and "aprovado" in parsed:
                return parsed
        except Exception:
            pass
    linhas = [l.strip() for l in stdout.splitlines() if l.strip()]
    for linha in reversed(linhas):
        if linha.startswith("{") and linha.endswith("}"):
            try:
                parsed = json.loads(linha)
                if isinstance(parsed, dict) and "aprovado" in parsed:
                    return parsed
            except Exception:
                continue
    return {
        "aprovado": False,
        "ok": [],
        "falhas": [f"qa.sh nao devolveu JSON valido (exit {returncode})"],
        "avisos": [],
    }


def cmd_qa(args: argparse.Namespace) -> None:
    runs_dir = Path(args.runs_dir)
    state = load_state(runs_dir, args.run_id)
    if state["no_atual"] != "qa_gate":
        emit(
            {"erro": f"run {args.run_id} esta em {state['no_atual']!r}, esperado 'qa_gate'"},
            exit_code=1,
        )

    qa_script = Path(args.qa_script).expanduser().resolve()
    if not qa_script.is_file():
        emit({"erro": f"qa_script nao encontrado: {qa_script}"}, exit_code=1)

    cmd = ["bash", str(qa_script), state["worktree"]]
    if state.get("criterios"):
        cmd.append(state["criterios"])

    timeout_s = args.qa_timeout
    if timeout_s < 1:
        emit({"erro": f"qa_timeout deve ser >= 1 (recebido: {timeout_s})"}, exit_code=1)

    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout_s)
        resultado = parse_qa_json(proc.stdout, proc.returncode)
        rc = proc.returncode
    except subprocess.TimeoutExpired:
        resultado = {
            "aprovado": False,
            "ok": [],
            "falhas": [f"qa.sh timeout apos {timeout_s}s"],
            "avisos": [],
        }
        rc = 124

    aprovado = bool(resultado.get("aprovado")) and rc == 0
    falhas = [str(x) for x in (resultado.get("falhas") or [])]
    oks = [str(x) for x in (resultado.get("ok") or [])]
    avisos = [str(x) for x in (resultado.get("avisos") or [])]

    state["tentativas_qa"] += 1
    state["ultimo_qa_ok"] = oks
    state["ultimo_qa_avisos"] = avisos

    if aprovado:
        state["ultimas_falhas"] = []
        transition(
            runs_dir,
            state,
            "revisor",
            "qa_aprovado",
            {"tentativa_qa": state["tentativas_qa"], "ok": oks, "avisos": avisos},
        )
        emit(
            {
                "ok": True,
                "aprovado": True,
                "state": state,
                "contexto_proximo_no": context_slice(state),
            }
        )

    # Reprovado pelo gate deterministico -> nao gasta token com revisor.
    state["revisor_chamadas_evitadas"] += 1
    state["ultimas_falhas"] = falhas or [f"qa_gate reprovado (exit {rc})"]
    if state["tentativas_qa"] >= state["max_retries_qa"]:
        transition(
            runs_dir,
            state,
            "escalar",
            "qa_estourou_max_retries",
            {"tentativa_qa": state["tentativas_qa"], "falhas": state["ultimas_falhas"]},
        )
    else:
        transition(
            runs_dir,
            state,
            "executor",
            "qa_reprovado_retry",
            {"tentativa_qa": state["tentativas_qa"], "falhas": state["ultimas_falhas"]},
        )
    emit(
        {
            "ok": True,
            "aprovado": False,
            "state": state,
            "contexto_proximo_no": context_slice(state),
        },
        exit_code=0,
    )


def cmd_revisao(args: argparse.Namespace) -> None:
    runs_dir = Path(args.runs_dir)
    state = load_state(runs_dir, args.run_id)
    if state["no_atual"] != "revisor":
        emit(
            {"erro": f"run {args.run_id} esta em {state['no_atual']!r}, esperado 'revisor'"},
            exit_code=1,
        )

    state["tentativas_rev"] += 1
    if args.modelo:
        state["modelo_revisor"] = args.modelo
    achados = [a.strip() for a in (args.achados or []) if a.strip()]

    if args.veredito == "aprovado":
        state["ultimas_falhas"] = []
        transition(
            runs_dir,
            state,
            "relatorio",
            "revisao_aprovada",
            {
                "tentativa_rev": state["tentativas_rev"],
                "modelo": state.get("modelo_revisor"),
                "achados": achados,
            },
        )
        emit(
            {
                "ok": True,
                "aprovado": True,
                "state": state,
                "metricas": compute_metrics(state),
                "contexto_proximo_no": context_slice(state),
            }
        )

    # Reprovado pelo revisor
    state["ultimas_falhas"] = achados or ["revisor reprovou sem detalhar achados"]
    if state["tentativas_rev"] >= state["max_retries_rev"]:
        transition(
            runs_dir,
            state,
            "escalar",
            "revisao_estourou_max_retries",
            {
                "tentativa_rev": state["tentativas_rev"],
                "modelo": state.get("modelo_revisor"),
                "achados": state["ultimas_falhas"],
            },
        )
    else:
        transition(
            runs_dir,
            state,
            "executor",
            "revisao_reprovada_retry",
            {
                "tentativa_rev": state["tentativas_rev"],
                "modelo": state.get("modelo_revisor"),
                "achados": state["ultimas_falhas"],
            },
        )
    emit(
        {
            "ok": True,
            "aprovado": False,
            "state": state,
            "metricas": compute_metrics(state),
            "contexto_proximo_no": context_slice(state),
        }
    )


def cmd_contexto(args: argparse.Namespace) -> None:
    runs_dir = Path(args.runs_dir)
    state = load_state(runs_dir, args.run_id)
    emit(context_slice(state))


def cmd_status(args: argparse.Namespace) -> None:
    runs_dir = Path(args.runs_dir)
    if args.listar:
        runs = []
        if runs_dir.is_dir():
            for sp in sorted(runs_dir.glob("*/state.json")):
                try:
                    st = json.loads(sp.read_text(encoding="utf-8"))
                    runs.append(
                        {
                            "run_id": st["run_id"],
                            "no_atual": st["no_atual"],
                            "status": st["status"],
                            "tentativas_qa": st["tentativas_qa"],
                            "tentativas_rev": st["tentativas_rev"],
                            "revisor_chamadas_evitadas": st["revisor_chamadas_evitadas"],
                            "atualizado_em": st["atualizado_em"],
                        }
                    )
                except Exception:
                    continue
        emit({"runs_dir": str(runs_dir), "total": len(runs), "runs": runs})

    if not args.run_id:
        emit({"erro": "informe --run-id ou --listar"}, exit_code=1)

    state = load_state(runs_dir, args.run_id)
    ep = events_path(runs_dir, args.run_id)
    total_eventos = 0
    if ep.is_file():
        total_eventos = sum(1 for _ in ep.open("r", encoding="utf-8"))
    emit(
        {
            "state": state,
            "metricas": compute_metrics(state),
            "total_eventos": total_eventos,
            "events_path": str(ep),
        }
    )


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        description="Orquestrador em grafo (Python stdlib) para linha de worktree."
    )
    p.add_argument(
        "--runs-dir",
        default=str(DEFAULT_RUNS_DIR),
        help=f"Diretorio de estado/audit trail (padrao: {DEFAULT_RUNS_DIR})",
    )
    sub = p.add_subparsers(dest="cmd", required=True)

    sp_ini = sub.add_parser("iniciar", help="Cria run, valida briefing e vai para executor.")
    sp_ini.add_argument("--worktree", required=True)
    sp_ini.add_argument("--criterios")
    sp_ini.add_argument("--run-id")
    sp_ini.add_argument(
        "--max-retries-qa",
        type=int,
        default=2,
        help="Total maximo de tentativas no qa_gate (>= 1; 2 = 1 retry real).",
    )
    sp_ini.add_argument(
        "--max-retries-rev",
        type=int,
        default=2,
        help="Total maximo de tentativas no revisor (>= 1; 2 = 1 retry real).",
    )
    sp_ini.set_defaults(func=cmd_iniciar)

    sp_ex = sub.add_parser("executor-ok", help="Marca conclusao do executor e vai para qa_gate.")
    sp_ex.add_argument("--run-id", required=True)
    sp_ex.add_argument("--modelo")
    sp_ex.add_argument("--nota")
    sp_ex.set_defaults(func=cmd_executor_ok)

    sp_qa = sub.add_parser(
        "qa",
        help="Roda qa.sh e aplica transicao deterministica (exit 0 mesmo se aprovado=false; leia o JSON).",
    )
    sp_qa.add_argument("--run-id", required=True)
    sp_qa.add_argument("--qa-script", default=str(DEFAULT_QA_SCRIPT))
    sp_qa.add_argument(
        "--qa-timeout",
        type=int,
        default=DEFAULT_QA_TIMEOUT,
        help=f"Timeout em segundos para execucao do qa.sh (padrao: {DEFAULT_QA_TIMEOUT}).",
    )
    sp_qa.set_defaults(func=cmd_qa)

    sp_rev = sub.add_parser(
        "revisao",
        help="Registra veredito do revisor read-only (exit 0 mesmo se aprovado=false; leia o JSON).",
    )
    sp_rev.add_argument("--run-id", required=True)
    sp_rev.add_argument("--veredito", choices=["aprovado", "reprovado"], required=True)
    sp_rev.add_argument("--modelo")
    sp_rev.add_argument("--achados", action="append", help="Pode repetir a flag.")
    sp_rev.set_defaults(func=cmd_revisao)

    sp_ctx = sub.add_parser("contexto", help="Devolve so o recorte JSON do no atual.")
    sp_ctx.add_argument("--run-id", required=True)
    sp_ctx.set_defaults(func=cmd_contexto)

    sp_st = sub.add_parser("status", help="Mostra estado/metricas de um run ou lista todos.")
    grp_st = sp_st.add_mutually_exclusive_group(required=True)
    grp_st.add_argument("--run-id")
    grp_st.add_argument("--listar", action="store_true")
    sp_st.set_defaults(func=cmd_status)

    return p


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
