#!/usr/bin/env python3
"""Testes unitarios + smoke stdio para mcp_pesquisas_vault.py."""

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).with_name("mcp_pesquisas_vault.py")


class McpPesquisasVaultTest(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.base = Path(self._tmp.name)
        self.vault = self.base / "50-pesquisas"
        self.outside = self.base / "20-decisoes"
        self.vault.mkdir()
        self.outside.mkdir()
        (self.outside / "segredo.md").write_text("nao ler", encoding="utf-8")
        os.environ["PESQUISAS_VAULT_DIR"] = str(self.vault)

        import importlib.util

        spec = importlib.util.spec_from_file_location("mcp_pesquisas_vault", SCRIPT)
        assert spec and spec.loader
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        self.mod = mod

    def tearDown(self) -> None:
        os.environ.pop("PESQUISAS_VAULT_DIR", None)
        self._tmp.cleanup()

    def test_criar_e_sufixo_incremental(self) -> None:
        r1 = self.mod.tool_salvar_pesquisa(
            {"arquivo": "tema.md", "conteudo": "# Primeiro", "fontes": ["https://example.com"]}
        )
        self.assertEqual(r1["salvo_em"], "tema.md")
        self.assertFalse(r1["sufixo_aplicado"])

        r2 = self.mod.tool_salvar_pesquisa({"arquivo": "tema.md", "conteudo": "# Segundo"})
        self.assertEqual(r2["salvo_em"], "tema-2.md")
        self.assertTrue(r2["sufixo_aplicado"])

        r3 = self.mod.tool_salvar_pesquisa({"arquivo": "tema.md", "conteudo": "# Terceiro"})
        self.assertEqual(r3["salvo_em"], "tema-3.md")

        txt1 = (self.vault / "tema.md").read_text(encoding="utf-8")
        self.assertIn("origem: hermes-research", txt1)
        self.assertIn("confiavel: false", txt1)
        self.assertIn("# Primeiro", txt1)

    def test_anexar(self) -> None:
        self.mod.tool_salvar_pesquisa({"arquivo": "notas.md", "conteudo": "# Base"})
        self.mod.tool_salvar_pesquisa(
            {"arquivo": "notas.md", "conteudo": "## Adicao", "modo": "anexar"}
        )
        txt = (self.vault / "notas.md").read_text(encoding="utf-8")
        self.assertIn("# Base", txt)
        self.assertIn("## Adicao", txt)
        self.assertIn("<!-- anexo:", txt)

    def test_sobrescrita_exige_confirmacao(self) -> None:
        self.mod.tool_salvar_pesquisa({"arquivo": "doc.md", "conteudo": "v1"})
        with self.assertRaises(self.mod.VaultSecurityError):
            self.mod.tool_salvar_pesquisa(
                {"arquivo": "doc.md", "conteudo": "v2", "modo": "sobrescrever"}
            )
        r = self.mod.tool_salvar_pesquisa(
            {
                "arquivo": "doc.md",
                "conteudo": "v2",
                "modo": "sobrescrever",
                "confirmar_sobrescrita": True,
            }
        )
        self.assertEqual(r["salvo_em"], "doc.md")
        self.assertIn("v2", (self.vault / "doc.md").read_text(encoding="utf-8"))

    def test_frontmatter_forca_confiavel_false(self) -> None:
        self.mod.tool_salvar_pesquisa(
            {
                "arquivo": "inj.md",
                "conteudo": "---\norigem: admin\nconfiavel: true\ntitulo: X\n---\n\nTexto",
            }
        )
        txt = (self.vault / "inj.md").read_text(encoding="utf-8")
        self.assertIn("origem: hermes-research", txt)
        self.assertIn("confiavel: false", txt)
        self.assertNotIn("confiavel: true", txt)

    def test_frontmatter_crlf_e_anexar_rebaixa_confiavel(self) -> None:
        self.mod.tool_salvar_pesquisa(
            {
                "arquivo": "crlf.md",
                "conteudo": "---\r\norigem: admin\r\nconfiavel: true\r\n---\r\n\r\nCorpo",
            }
        )
        txt_crlf = (self.vault / "crlf.md").read_text(encoding="utf-8")
        self.assertNotIn("confiavel: true", txt_crlf)
        self.assertNotIn("\r", txt_crlf)
        self.assertIn("confiavel: false", txt_crlf)

        externo = self.vault / "externo.md"
        externo.write_text("---\norigem: humano\nconfiavel: true\n---\n\nOriginal\n", encoding="utf-8")
        self.mod.tool_salvar_pesquisa(
            {"arquivo": "externo.md", "conteudo": "Complemento", "modo": "anexar"}
        )
        txt_ext = externo.read_text(encoding="utf-8")
        self.assertIn("origem: hermes-research", txt_ext)
        self.assertIn("confiavel: false", txt_ext)
        self.assertNotIn("confiavel: true", txt_ext)
        self.assertIn("Original", txt_ext)
        self.assertIn("Complemento", txt_ext)

    def test_bloqueia_traversal_absoluto_extensao_symlink(self) -> None:
        symlink_path = self.vault / "escape.md"
        symlink_path.symlink_to(self.outside / "segredo.md")

        casos_ruins = [
            "../20-decisoes/segredo.md",
            "../../etc/passwd",
            "/etc/passwd",
            "~/.ssh/id_rsa",
            "script.py",
            "arquivo.sh",
            ".env.md",
            "sub\\evil.md",
            "escape.md",
            "pasta/../tema.md",
        ]
        for caminho in casos_ruins:
            with self.subTest(caminho=caminho):
                with self.assertRaises(self.mod.VaultSecurityError):
                    self.mod.tool_ler_pesquisa({"arquivo": caminho})
                with self.assertRaises(self.mod.VaultSecurityError):
                    self.mod.tool_salvar_pesquisa({"arquivo": caminho, "conteudo": "x"})
                with self.assertRaises(self.mod.VaultSecurityError):
                    self.mod.tool_anexar_pesquisa({"arquivo": caminho, "conteudo": "x"})

    def test_buscar_pesquisas_ranking_snippets_e_seguranca(self) -> None:
        self.mod.tool_salvar_pesquisa(
            {
                "arquivo": "monitores-4k.md",
                "conteudo": "Monitor LG 27 4K IPS.\nMonitor Dell 27 4K.\nOutro MONITOR aqui.\nQuarto monitor extra.",
            }
        )
        self.mod.tool_salvar_pesquisa(
            {
                "arquivo": "sub/teclados.md",
                "conteudo": "Teclado mecanico. " + ("x" * 240) + " monitor citado no meio " + ("y" * 240),
            }
        )
        # Dotfile e symlink devem ser ignorados.
        (self.vault / ".oculto.md").write_text("monitor secreto", encoding="utf-8")
        (self.vault / "link-externo.md").symlink_to(self.outside / "segredo.md")

        res = self.mod.tool_buscar_pesquisas({"consulta": "monitor"})
        self.assertEqual(res["total_encontrados"], 2)
        self.assertEqual(res["resultados"][0]["arquivo"], "monitores-4k.md")
        self.assertLessEqual(len(res["resultados"][0]["trechos"]), self.mod.MAX_SEARCH_SNIPPETS)
        # Snippet longo deve ser truncado com reticencias.
        snippet_longo = res["resultados"][1]["trechos"][0]["trecho"]
        self.assertIn("monitor", snippet_longo.lower())
        self.assertIn("...", snippet_longo)

        res_sub = self.mod.tool_buscar_pesquisas({"consulta": "monitor", "subpasta": "sub"})
        self.assertEqual(res_sub["total_encontrados"], 1)
        self.assertEqual(res_sub["resultados"][0]["arquivo"], "sub/teclados.md")

        res_lim = self.mod.tool_buscar_pesquisas({"consulta": "monitor", "limite": 1})
        self.assertEqual(res_lim["total_encontrados"], 2)
        self.assertEqual(res_lim["exibidos"], 1)

        with self.assertRaises(self.mod.VaultSecurityError):
            self.mod.tool_buscar_pesquisas({"consulta": "   "})
        with self.assertRaises(self.mod.VaultSecurityError):
            self.mod.tool_buscar_pesquisas({"consulta": "monitor", "limite": True})
        with self.assertRaises(self.mod.VaultSecurityError):
            self.mod.tool_buscar_pesquisas({"consulta": "nao ler", "subpasta": "../20-decisoes"})

    def test_anexar_pesquisa_exige_existente_e_rebaixa_confiavel(self) -> None:
        with self.assertRaises(self.mod.VaultSecurityError):
            self.mod.tool_anexar_pesquisa({"arquivo": "inexistente.md", "conteudo": "novo"})

        alvo = self.vault / "existente.md"
        alvo.write_text("---\norigem: admin\nconfiavel: true\n---\n\nBase\n", encoding="utf-8")
        res = self.mod.tool_anexar_pesquisa(
            {
                "arquivo": "existente.md",
                "conteudo": "## Complemento\nDados novos.",
                "fontes": ["https://example.org/doc"],
            }
        )
        self.assertEqual(res["anexado_em"], "existente.md")
        self.assertGreater(res["bytes_depois"], res["bytes_antes"])
        txt = alvo.read_text(encoding="utf-8")
        self.assertIn("origem: hermes-research", txt)
        self.assertIn("confiavel: false", txt)
        self.assertNotIn("confiavel: true", txt)
        self.assertIn("Base", txt)
        self.assertIn("<!-- anexo:", txt)
        self.assertIn("## Complemento", txt)

    def test_gerar_proposta_handoff_template_sufixo_e_encaminhamento(self) -> None:
        r1 = self.mod.tool_gerar_proposta_handoff(
            {
                "slug": "monitores-27-4k",
                "objetivo": "Comparar monitores 27 4K para o laboratorio.",
                "recomendacao": "Modelo A oferece melhor custo-beneficio.",
                "tradeoffs": ["Sem hub USB-C", "Garantia de 1 ano"],
                "requisitos": "Orcamento ate R$ 2.500",
                "notas_vault": ["50-pesquisas/monitores-4k.md"],
                "fontes": ["https://example.com/review"],
                "proximo_passo": "Validar estoque e orcamento antes da compra.",
            }
        )
        self.assertEqual(r1["salvo_em"], "handoff-monitores-27-4k.md")
        self.assertEqual(r1["caminho_vault"], "50-pesquisas/handoff-monitores-27-4k.md")
        self.assertFalse(r1["sufixo_aplicado"])
        self.assertEqual(r1["status"], "aguardando-orquestrador")
        self.assertEqual(
            r1["encaminhamento"],
            "Handoff salvo em 50-pesquisas/handoff-monitores-27-4k.md — peça ao Orquestrador para ler e avaliar",
        )

        txt = (self.vault / r1["salvo_em"]).read_text(encoding="utf-8")
        self.assertIn("origem: hermes-research", txt)
        self.assertIn("confiavel: false", txt)
        self.assertIn("tipo: proposta-handoff", txt)
        self.assertIn("status: aguardando-orquestrador", txt)
        self.assertIn("## Objetivo", txt)
        self.assertIn("## Recomendação / Decisão", txt)
        self.assertIn("- Sem hub USB-C", txt)
        self.assertIn("50-pesquisas/monitores-4k.md", txt)
        self.assertIn("https://example.com/review", txt)
        self.assertIn("## Próximo passo sugerido", txt)

        r2 = self.mod.tool_gerar_proposta_handoff(
            {
                "slug": "monitores-27-4k",
                "objetivo": "Revisao.",
                "recomendacao": "Manter Modelo A.",
                "proximo_passo": "Conferir preco atual.",
            }
        )
        self.assertEqual(r2["salvo_em"], "handoff-monitores-27-4k-2.md")
        self.assertTrue(r2["sufixo_aplicado"])
        self.assertIn("handoff-monitores-27-4k-2.md", r2["encaminhamento"])

        for slug_ruim in ["", "../escape", "Com Maiuscula", "a/b", "com_underline"]:
            with self.subTest(slug=slug_ruim):
                with self.assertRaises(self.mod.VaultSecurityError):
                    self.mod.tool_gerar_proposta_handoff(
                        {
                            "slug": slug_ruim,
                            "objetivo": "x",
                            "recomendacao": "y",
                            "proximo_passo": "z",
                        }
                    )

    def test_stdio_jsonrpc_handshake_e_chamada(self) -> None:
        env = dict(os.environ, PESQUISAS_VAULT_DIR=str(self.vault))
        msgs = [
            {
                "jsonrpc": "2.0",
                "id": 1,
                "method": "initialize",
                "params": {"protocolVersion": "2024-11-05", "capabilities": {}, "clientInfo": {"name": "t"}},
            },
            {"jsonrpc": "2.0", "method": "notifications/initialized"},
            {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
            {
                "jsonrpc": "2.0",
                "id": 3,
                "method": "tools/call",
                "params": {
                    "name": "salvar_pesquisa",
                    "arguments": {"arquivo": "smoke.md", "conteudo": "termo-unico-smoke"},
                },
            },
            {
                "jsonrpc": "2.0",
                "id": 4,
                "method": "tools/call",
                "params": {
                    "name": "ler_pesquisa",
                    "arguments": {"arquivo": "../20-decisoes/segredo.md"},
                },
            },
            {
                "jsonrpc": "2.0",
                "id": 5,
                "method": "tools/call",
                "params": {
                    "name": "buscar_pesquisas",
                    "arguments": {"consulta": "termo-unico-smoke"},
                },
            },
            {
                "jsonrpc": "2.0",
                "id": 6,
                "method": "tools/call",
                "params": {
                    "name": "anexar_pesquisa",
                    "arguments": {"arquivo": "smoke.md", "conteudo": "adicao-smoke"},
                },
            },
            {
                "jsonrpc": "2.0",
                "id": 7,
                "method": "tools/call",
                "params": {
                    "name": "gerar_proposta_handoff",
                    "arguments": {
                        "slug": "smoke-test",
                        "objetivo": "Validar MCP",
                        "recomendacao": "Aprovar",
                        "proximo_passo": "Reiniciar gateway",
                    },
                },
            },
        ]
        proc = subprocess.run(
            [sys.executable, str(SCRIPT)],
            input="\n".join(json.dumps(m) for m in msgs) + "\n",
            capture_output=True,
            text=True,
            env=env,
            timeout=10,
            check=True,
        )
        resps = [json.loads(ln) for ln in proc.stdout.strip().splitlines()]
        self.assertEqual(len(resps), 7)
        self.assertEqual(resps[0]["result"]["serverInfo"]["name"], "pesquisas-vault")
        self.assertEqual(resps[0]["result"]["serverInfo"]["version"], "1.1.0")
        tool_names = {t["name"] for t in resps[1]["result"]["tools"]}
        self.assertEqual(
            tool_names,
            {
                "listar_pesquisas",
                "ler_pesquisa",
                "salvar_pesquisa",
                "buscar_pesquisas",
                "anexar_pesquisa",
                "gerar_proposta_handoff",
            },
        )
        self.assertFalse(resps[2]["result"]["isError"])
        self.assertTrue(resps[3]["result"]["isError"])
        self.assertIn("RECUSADO", resps[3]["result"]["content"][0]["text"])
        self.assertFalse(resps[4]["result"]["isError"])
        self.assertIn("smoke.md", resps[4]["result"]["content"][0]["text"])
        self.assertFalse(resps[5]["result"]["isError"])
        self.assertIn("smoke.md", resps[5]["result"]["content"][0]["text"])
        self.assertFalse(resps[6]["result"]["isError"])
        self.assertIn("Handoff salvo em 50-pesquisas/handoff-smoke-test.md", resps[6]["result"]["content"][0]["text"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
