#!/usr/bin/env python3
"""Coleta logs suspeitos das últimas 24h dos containers do LabMaker e roda triagem_lote (--perfil logs)."""

from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

CONTAINERS = [
    "labmaker_api",
    "labmaker_frontend",
    "labmaker_db",
    "freellmapi-freellmapi-1",
]
MAX_ITEMS = 30
MIN_SEVERIDADE = 7.0
SCRATCH_DIR = Path.home() / ".hermes" / "cache" / "scratch"
JSONL_PATH = SCRATCH_DIR / "logs_matinal.jsonl"
REPORT_PATH = SCRATCH_DIR / "logs_matinal_report.json"
TRIAGEM_SCRIPT = Path.home() / ".hermes" / "skills" / "jev" / "jev-triagem-lote" / "scripts" / "triagem_lote.py"

ERR_RE = re.compile(
    r"\b(error|err|exception|traceback|fatal|panic|critical|timeout|timed out|refused|502|503|504|oom|killed|failed)\b",
    re.IGNORECASE,
)
NOISE_RE = re.compile(
    r"(GET\s+/health\s+HTTP/\d\.\d\"\s+200|GET\s+/api/health\s+HTTP/\d\.\d\"\s+200)",
    re.IGNORECASE,
)
TS_PREFIX_RE = re.compile(r"^\d{4}-\d{2}-\d{2}[T\s]\d{2}:\d{2}:\d{2}(?:[.,]\d+)?Z?\s*")


def collect_logs() -> tuple[list[dict], list[str]]:
    items: list[dict] = []
    seen: set[tuple[str, str]] = set()
    missing: list[str] = []

    for name in CONTAINERS:
        proc = subprocess.run(
            ["docker", "logs", "--since", "24h", "--tail", "500", name],
            text=True,
            capture_output=True,
            timeout=20,
        )
        if proc.returncode != 0:
            missing.append(name)
            continue

        combined = (proc.stdout or "") + "\n" + (proc.stderr or "")
        for line in combined.splitlines():
            line_s = line.strip()
            if not line_s or NOISE_RE.search(line_s):
                continue
            if not ERR_RE.search(line_s):
                continue
            norm = TS_PREFIX_RE.sub("", line_s)[:220]
            key = (name, norm)
            if key in seen:
                continue
            seen.add(key)
            items.append(
                {
                    "id": f"{name}-{len(items) + 1:02d}",
                    "container": name,
                    "content": line_s[:1000],
                }
            )

    if len(items) > MAX_ITEMS:
        items = items[-MAX_ITEMS:]
    return items, missing


def main() -> int:
    SCRATCH_DIR.mkdir(parents=True, exist_ok=True)
    items, missing = collect_logs()

    if not items:
        extra = f" (indisponíveis: {', '.join(missing)})" if missing else ""
        print(f"0 alertas críticos{extra}")
        return 0

    with JSONL_PATH.open("w", encoding="utf-8") as fh:
        for row in items:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")

    proc = subprocess.run(
        [
            sys.executable,
            str(TRIAGEM_SCRIPT),
            "--perfil",
            "logs",
            "--source",
            str(JSONL_PATH),
            "--limit",
            str(MAX_ITEMS),
            "--min-rel",
            str(MIN_SEVERIDADE),
            "--dry-run",
            "--out",
            str(REPORT_PATH),
        ],
        text=True,
        capture_output=True,
        timeout=300,
    )
    if proc.returncode != 0:
        err = (proc.stderr or proc.stdout or "erro desconhecido").strip().splitlines()[-1]
        print(f"falha na triagem ({err})")
        return 1

    report = json.loads(REPORT_PATH.read_text(encoding="utf-8"))
    container_by_id = {row["id"]: row["container"] for row in items}

    criticos = [
        r
        for r in report.get("results", [])
        if float(r.get("jev", {}).get("severidade", 0.0)) >= MIN_SEVERIDADE
        and r.get("jev", {}).get("componente") != "ruido"
    ]

    if not criticos:
        print(f"0 alertas críticos ({len(items)} suspeitos filtrados pelo Jev)")
        return 0

    print(f"{len(criticos)} alerta(s) crítico(s):")
    for r in criticos[:3]:
        cont = container_by_id.get(r["id"], r.get("jev", {}).get("componente", "?"))
        sev = r.get("jev", {}).get("severidade", "?")
        sug = r.get("suggestion") or {}
        diag = sug.get("diagnostico") or r.get("llm_error") or "sem diagnóstico"
        acao = sug.get("proxima_acao") or ""
        if acao:
            print(f"- [{cont} sev {sev}] {diag} | ação: {acao}")
        else:
            print(f"- [{cont} sev {sev}] {diag}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
