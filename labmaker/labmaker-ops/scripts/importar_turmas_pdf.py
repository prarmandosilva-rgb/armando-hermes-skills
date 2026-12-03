#!/usr/bin/env python3
# ============================================================
# importar_turmas_pdf.py — turmas reais a partir das fichas de
# frequencia da SED (PDF), com desativacao das turmas ficticias.
#
# Por que existe: o piloto roda com o aluno real da professora. O
# PDF oficial da SED ja traz turma, serie/curso, nome e matricula;
digitar 94 nomes a mao e o caminho garantido para erro.
#
# Uso (dentro do container da API, ver labmaker-ops):
#   python importar_turmas_pdf.py 203.pdf 204.pdf ...        # dry-run
#   python importar_turmas_pdf.py 203.pdf ... --aplicar
#
# Regras que custaram iteracao (nao simplificar):
#  - o pypdf JUNTA o cabecalho com a linha do aluno no texto extraido:
#    regex de aluno ancorada em ^...$ devolve zero aluno. Sem ancoras.
#  - a ficha escreve lixo de coluna no fim do nome (". . . 0"): limpar.
#  - nome truncado em ~40 chars vem da fonte: nao completar por conta.
#  - turma ficticia (-DEMO): desativar os alunos a tira do roster, mas NAO
#    tira a turma do seletor (turmas nao tem coluna ativo). Para sumir da
#    tela use --apagar-ficticias (apaga alunos e depois a turma).
# ============================================================
import argparse
import json
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, os.getenv("APP_DIR", "/app"))

from sqlalchemy import create_engine, text  # noqa: E402

DOMINIO = "estudante.sed.sc.gov.br"
TURMAS_FICTICIAS = ("-DEMO",)

# "5777 - NOVO ENSINO MEDIO INTEGRAL 203" / "4782 - TECNICO EM PORTOS INTEGRAL 302"
RE_CABECALHO = re.compile(r"^(\d{4})\s*-\s*(.+?)\s+(\d{3})\s*$", re.MULTILINE)
# Aluno: matricula de 10 digitos + nome, em QUALQUER posicao da linha.
RE_ALUNO = re.compile(r"(?<!\d)(\d{10})\s*([A-Z\u00c1\u00c9\u00cd\u00d3\u00da\u00c2\u00ca\u00d4\u00c3\u00d5\u00c7\u00dc][^\d\n]{2,70})")


def engine_url() -> str:
    url = os.getenv("DATABASE_URL")
    if url:
        return url
    return ("postgresql+psycopg2://%s:%s@%s:5432/%s" % (
        os.getenv("POSTGRES_USER", "admin"), os.getenv("POSTGRES_PASSWORD", ""),
        os.getenv("POSTGRES_HOST", "labmaker_db"), os.getenv("POSTGRES_DB", "labmaker_db")))


def limpar_nome(bruto: str) -> str:
    nome = re.sub(r"(\s*\.\s*)+(\s*0\s*)?$", "", bruto).strip()
    return re.sub(r"\s+", " ", nome).rstrip(" .")


def ler_pdf(caminho: Path) -> dict:
    from pypdf import PdfReader
    texto = "\n".join((p.extract_text() or "") for p in PdfReader(str(caminho)).pages)
    m = RE_CABECALHO.search(texto)
    if not m:
        raise SystemExit(f"cabecalho da turma nao encontrado em {caminho.name}")
    curso_cod, curso, turma = m.groups()
    vistos, alunos = set(), []
    for matricula, bruto in RE_ALUNO.findall(texto):
        nome = limpar_nome(bruto)
        if len(nome) < 4 or "FICHA DE FREQ" in nome.upper() or matricula in vistos:
            continue
        vistos.add(matricula)
        alunos.append({"matricula": matricula, "nome": nome})
    return {"arquivo": caminho.name, "curso_codigo": curso_cod,
            "curso": curso.title(), "turma": turma, "alunos": alunos}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("pdfs", nargs="+")
    ap.add_argument("--aplicar", action="store_true")
    ap.add_argument("--desativar-ficticias", default=",".join(TURMAS_FICTICIAS))
    ap.add_argument("--apagar-ficticias", action="store_true",
                    help="apaga as turmas ficticias (e os alunos) para sairem do seletor")
    args = ap.parse_args()

    fichas = [ler_pdf(Path(p)) for p in args.pdfs]
    resumo = {f["turma"]: {"curso": f["curso"], "alunos": len(f["alunos"])} for f in fichas}
    print(json.dumps({"turmas": resumo,
                      "total_alunos": sum(len(f["alunos"]) for f in fichas),
                      "aplicar": args.aplicar}, ensure_ascii=False, indent=1))
    if not args.aplicar:
        return 0

    engine = create_engine(engine_url())
    with engine.begin() as conn:
        for f in fichas:
            serie = f"{f['curso']} {f['turma']}"
            turma_id = conn.execute(text("""
                INSERT INTO turmas (nome, serie, qtd_alunos) VALUES (:n, :s, :q)
                ON CONFLICT (nome) DO UPDATE SET serie = EXCLUDED.serie,
                                                qtd_alunos = EXCLUDED.qtd_alunos
                RETURNING id"""),
                {"n": f["turma"], "s": serie, "q": len(f["alunos"])}).scalar_one()
            for a in f["alunos"]:
                conn.execute(text("""
                    INSERT INTO alunos (turma_id, nome, ativo, email)
                    VALUES (:t, :n, true, :e)
                    ON CONFLICT (turma_id, nome) DO UPDATE SET
                        ativo = true, email = COALESCE(alunos.email, EXCLUDED.email)"""),
                    {"t": turma_id, "n": a["nome"],
                     "e": f"{a['matricula']}@{DOMINIO}"})
        desativados = 0
        for sufixo in [s for s in args.desativar_ficticias.split(",") if s.strip()]:
            desativados += conn.execute(text("""
                UPDATE alunos a SET ativo = false FROM turmas t
                WHERE a.turma_id = t.id AND t.nome LIKE :p AND a.ativo = true"""),
                {"p": f"%{sufixo.strip()}"}).rowcount
        apagadas = 0
        if args.apagar_ficticias:
            for sufixo in [s for s in args.desativar_ficticias.split(",") if s.strip()]:
                padrao = f"%{sufixo.strip()}%"
                conn.execute(text("DELETE FROM alunos WHERE turma_id IN "
                                  "(SELECT id FROM turmas WHERE nome LIKE :p)"),
                             {"p": padrao})
                apagadas += conn.execute(
                    text("DELETE FROM turmas WHERE nome LIKE :p"),
                    {"p": padrao}).rowcount
        ativos = conn.execute(text("""
            SELECT t.nome, count(a.id) FROM turmas t
            LEFT JOIN alunos a ON a.turma_id = t.id AND a.ativo
            GROUP BY t.nome ORDER BY t.nome""")).all()
    print(json.dumps({"gravado": True, "alunos_desativados": desativados,
                      "turmas_apagadas": apagadas,
                      "turmas": {r[0]: int(r[1]) for r in ativos}},
                     ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
