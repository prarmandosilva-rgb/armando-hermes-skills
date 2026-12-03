#!/usr/bin/env python3
"""Probe mobile do portal do professor (LabMaker) — métricas, não opinião.

Uso:
  ~/.hermes/browser-venv/bin/python qa_mobile_probe.py [porta] [diretorio_de_saida]

Mede, em viewport 390x844 com a identidade de teste injetada por header:
  - overflow horizontal em cada tela
  - altura do iframe da SD vs altura real do documento (truncamento)
  - quantidade de <h1> dentro do documento da SD
  - formato/validação do campo de data (31/02, 01/01/2020, 12/01/2026)
  - erros de console/pageerror
Imprime um JSON e salva screenshots. Não escreve no banco; abrir SD existente e
validar data NÃO submete reserva nem gera plano.
"""
import json
import os
import sys

from playwright.sync_api import sync_playwright

PORT = sys.argv[1] if len(sys.argv) > 1 else "3000"
OUT = sys.argv[2] if len(sys.argv) > 2 else "/home/armando/.hermes/cache/scratch/qa_probe"
EMAIL = "teste.qa@labmaker.institucional"
BASE = f"http://127.0.0.1:{PORT}/"
os.makedirs(OUT, exist_ok=True)

res = {}
errs = []

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True, args=["--no-sandbox"])
    ctx = browser.new_context(
        viewport={"width": 390, "height": 844},
        device_scale_factor=2,
        is_mobile=True,
        has_touch=True,
        extra_http_headers={"cf-access-authenticated-user-email": EMAIL},
    )
    pg = ctx.new_page()
    pg.on("console", lambda m: errs.append(f"{m.type}: {m.text[:160]}")
          if m.type in ("error", "warning") else None)
    pg.on("pageerror", lambda e: errs.append(f"pageerror: {str(e)[:160]}"))

    def overflow(tag):
        v = pg.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
        res[f"overflow_{tag}"] = v

    # --- agenda: formato e validação da data
    pg.goto(BASE, wait_until="load", timeout=45000)
    pg.wait_for_timeout(1500)
    pg.get_by_role("button", name="Agendar Aula", exact=True).first.click()
    pg.wait_for_timeout(1500)
    iso = pg.query_selector("input[type=date]")
    txt = pg.query_selector("input[placeholder*='DD/MM']")
    res["campo_data"] = "nativo(ISO)" if iso else ("texto DD/MM" if txt else "ausente")
    alvo = iso or txt
    if alvo:
        casos = {}
        for valor in ("31/02/2026", "01/01/2020", "12/01/2026", "01/12/2026"):
            try:
                alvo.fill(valor)
            except Exception:
                alvo.fill("2026-12-01") if iso else None
            pg.wait_for_timeout(600)
            corpo = pg.inner_text("body")
            msg = next((l for l in corpo.split("\n") if any(
                k in l.lower() for k in ("formato dd/mm", "já passou", "inválid"))), None)
            casos[valor] = {"msg": msg, "valor_no_campo": (iso or txt).input_value()}
        res["validacao_data"] = casos
    overflow("agenda")
    pg.screenshot(path=f"{OUT}/probe_agenda.png", full_page=True)

    # --- SD reaberta: truncamento e título
    pg.goto(BASE, wait_until="load", timeout=45000)
    pg.wait_for_timeout(1200)
    pg.get_by_role("button", name="Minhas SDs", exact=True).first.click()
    pg.wait_for_timeout(2000)
    pg.get_by_text("Física ·", exact=False).first.click()
    pg.wait_for_timeout(3500)
    res["iframe"] = pg.evaluate("""() => {
        const f = document.querySelector('iframe');
        if (!f) return null;
        const r = f.getBoundingClientRect();
        return {h: Math.round(r.height),
                conteudo: f.contentDocument ? f.contentDocument.documentElement.scrollHeight : null};
    }""")
    res["h1_dentro_do_documento"] = pg.evaluate("""() => {
        const f = document.querySelector('iframe');
        try { return f.contentDocument.querySelectorAll('h1').length; } catch (e) { return 'erro'; }
    }""")
    res["h2_dentro_do_documento"] = pg.evaluate("""() => {
        const f = document.querySelector('iframe');
        try { return f.contentDocument.querySelectorAll('h2').length; } catch (e) { return 'erro'; }
    }""")
    res["instrucao_morta"] = "Caso aceite a sugestão" in pg.inner_text("body")
    overflow("sd")
    pg.screenshot(path=f"{OUT}/probe_sd.png", full_page=False)

    res["console_erros"] = errs[:10]
    browser.close()

truncado = None
if res.get("iframe"):
    h, c = res["iframe"].get("h"), res["iframe"].get("conteudo")
    truncado = bool(h and c and h + 50 < c)
res["sd_truncada"] = truncado
print(json.dumps({"porta": PORT, **res}, indent=2, ensure_ascii=False))
