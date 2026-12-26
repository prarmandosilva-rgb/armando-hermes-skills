#!/usr/bin/env python3
"""Micro-MCP server (stdio, JSON-RPC 2.0) restrito a ~/vault-labmaker/50-pesquisas/.

Sem dependencias externas (apenas stdlib Python).
Garantias de seguranca:
- Travado por realpath() em PESQUISAS_VAULT_DIR (default: ~/vault-labmaker/50-pesquisas).
- Bloqueia path traversal (..), caminhos absolutos, backslashes, dotfiles, null bytes e symlinks.
- Aceita apenas arquivos .md com limite de tamanho (256 KiB).
- Protecao contra sobrescrita acidental:
  - modo="criar" (padrao): nunca sobrescreve; aplica sufixo incremental (-2, -3, ...).
  - modo="anexar": acrescenta secao com timestamp ao final (respeitando limite de tamanho).
  - modo="sobrescrever": exige confirmar_sobrescrita=true explicitamente.
- Garante frontmatter YAML com origem: hermes-research e confiavel: false.
"""

from __future__ import annotations

import json
import os
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

PROTOCOL_VERSION = "2024-11-05"
SERVER_NAME = "pesquisas-vault"
SERVER_VERSION = "1.0.0"

DEFAULT_VAULT_DIR = "/home/armando/vault-labmaker/50-pesquisas"
MAX_BYTES = 256 * 1024  # 256 KiB
MAX_INCREMENT = 999
SAFE_SEGMENT_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$")


class VaultSecurityError(ValueError):
    """Erro de validacao ou tentativa de acesso fora da pasta permitida."""


def _root_dir() -> Path:
    raw = os.environ.get("PESQUISAS_VAULT_DIR", DEFAULT_VAULT_DIR)
    root = Path(os.path.realpath(raw))
    if not root.exists() or not root.is_dir():
        raise VaultSecurityError(f"Diretorio raiz invalido ou inexistente: {root}")
    return root


def _agora_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _validar_relpath(raw: str, exigir_md: bool = True) -> Path:
    if not isinstance(raw, str):
        raise VaultSecurityError("Caminho deve ser string.")
    s = raw.strip()
    if not s or "\x00" in s:
        raise VaultSecurityError("Caminho vazio ou contem byte nulo.")
    if "\\" in s:
        raise VaultSecurityError("Barra invertida nao permitida.")
    if s.startswith("/") or s.startswith("~"):
        raise VaultSecurityError("Apenas caminhos relativos dentro de 50-pesquisas/ sao permitidos.")

    parts = [p for p in s.split("/") if p != ""]
    if not parts:
        raise VaultSecurityError("Caminho relativo vazio.")

    for part in parts:
        if part in (".", "..") or part.startswith("."):
            raise VaultSecurityError(f"Segmento proibido: {part!r}")
        if not SAFE_SEGMENT_RE.match(part):
            raise VaultSecurityError(
                f"Segmento contem caracteres invalidos: {part!r} (use apenas letras, numeros, '.', '_' e '-')."
            )

    rel = Path(*parts)
    if exigir_md and rel.suffix.lower() != ".md":
        raise VaultSecurityError("Apenas arquivos com extensao .md sao permitidos.")
    return rel


def _resolver_seguro(raw: str, exigir_md: bool = True) -> tuple[Path, Path]:
    root = _root_dir()
    rel = _validar_relpath(raw, exigir_md=exigir_md)

    # Verifica symlinks em cada componente intermediario e no alvo.
    cursor = root
    for part in rel.parts:
        cursor = cursor / part
        if cursor.is_symlink():
            raise VaultSecurityError(f"Symlink nao permitido: {rel}")

    resolved = Path(os.path.realpath(root / rel))
    try:
        resolved.relative_to(root)
    except ValueError as exc:
        raise VaultSecurityError("Caminho escapa do diretorio permitido (50-pesquisas/).") from exc

    if resolved == root and exigir_md:
        raise VaultSecurityError("Informe um arquivo .md valido.")
    return root, resolved


def _normalizar_quebras(texto: str) -> str:
    return texto.replace("\r\n", "\n").replace("\r", "\n")


def _ler_bytes_nofollow(alvo: Path, limite: int) -> bytes:
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0)
    try:
        fd = os.open(str(alvo), flags)
    except OSError as exc:
        raise VaultSecurityError(f"Nao foi possivel abrir o arquivo com seguranca: {alvo.name}") from exc
    try:
        st = os.fstat(fd)
        if st.st_size > limite:
            raise VaultSecurityError(
                f"Arquivo excede o limite de leitura ({st.st_size} > {limite} bytes)."
            )
        chunks: list[bytes] = []
        total = 0
        while True:
            buf = os.read(fd, 65536)
            if not buf:
                break
            total += len(buf)
            if total > limite:
                raise VaultSecurityError(f"Arquivo excede o limite de leitura ({limite} bytes).")
            chunks.append(buf)
        return b"".join(chunks)
    finally:
        os.close(fd)


def _escrever_atomico_nofollow(alvo: Path, dados: bytes) -> None:
    tmp = alvo.parent / f".{alvo.name}.tmp.{os.getpid()}"
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0)
    fd = os.open(str(tmp), flags, 0o644)
    try:
        try:
            view = memoryview(dados)
            escrito = 0
            while escrito < len(dados):
                escrito += os.write(fd, view[escrito:])
        finally:
            os.close(fd)
        os.replace(tmp, alvo)
    except Exception:
        try:
            tmp.unlink(missing_ok=True)
        except OSError:
            pass
        raise


def _normalizar_frontmatter(conteudo: str, fontes: list[str] | None = None) -> str:
    """Garante frontmatter com origem: hermes-research e confiavel: false."""
    conteudo = _normalizar_quebras(conteudo)
    fontes_limpas = [str(f).strip() for f in (fontes or []) if str(f).strip()][:50]
    agora = _agora_iso()

    if conteudo.startswith("---\n"):
        end_idx = conteudo.find("\n---\n", 4)
        if end_idx != -1:
            fm_body = conteudo[4:end_idx]
            rest = conteudo[end_idx + 5 :]
            linhas = [
                ln
                for ln in fm_body.splitlines()
                if not re.match(r"^\s*(origem|confiavel)\s*:", ln, flags=re.IGNORECASE)
            ]
            linhas.insert(0, "origem: hermes-research")
            linhas.insert(1, "confiavel: false")
            if fontes_limpas and not any(re.match(r"^\s*fontes\s*:", ln) for ln in linhas):
                linhas.append("fontes:")
                for f in fontes_limpas:
                    linhas.append(f"  - {json.dumps(f, ensure_ascii=False)}")
            return "---\n" + "\n".join(linhas) + "\n---\n" + rest

    linhas = [
        "---",
        "origem: hermes-research",
        "confiavel: false",
        f"criado_em: {agora}",
    ]
    if fontes_limpas:
        linhas.append("fontes:")
        for f in fontes_limpas:
            linhas.append(f"  - {json.dumps(f, ensure_ascii=False)}")
    linhas.append("---")
    return "\n".join(linhas) + "\n\n" + conteudo.lstrip("\n")


def _escolher_caminho_livre(root: Path, alvo: Path) -> tuple[Path, bool]:
    if not alvo.exists():
        return alvo, False
    stem = alvo.stem
    suffix = alvo.suffix
    parent = alvo.parent
    for i in range(2, MAX_INCREMENT + 1):
        candidato = parent / f"{stem}-{i}{suffix}"
        if candidato.is_symlink():
            continue
        try:
            Path(os.path.realpath(candidato)).relative_to(root)
        except ValueError:
            raise VaultSecurityError("Caminho incremental escapa do diretorio permitido.")
        if not candidato.exists():
            return candidato, True
    raise VaultSecurityError(f"Limite de sufixos incrementais atingido para {alvo.name}.")


def tool_listar_pesquisas(args: dict[str, Any]) -> dict[str, Any]:
    root = _root_dir()
    sub = str(args.get("subpasta", "") or "").strip()
    if sub:
        _, base = _resolver_seguro(sub, exigir_md=False)
        if not base.exists() or not base.is_dir():
            raise VaultSecurityError(f"Subpasta nao encontrada: {sub}")
    else:
        base = root

    arquivos: list[dict[str, Any]] = []
    for dirpath, dirnames, filenames in os.walk(base, followlinks=False):
        # Ignora diretorios ocultos e symlinks
        dirnames[:] = sorted(
            d for d in dirnames if not d.startswith(".") and not (Path(dirpath) / d).is_symlink()
        )
        for fname in sorted(filenames):
            if fname.startswith(".") or not fname.lower().endswith(".md"):
                continue
            full = Path(dirpath) / fname
            if full.is_symlink():
                continue
            try:
                resolved = Path(os.path.realpath(full))
                rel = resolved.relative_to(root)
            except ValueError:
                continue
            st = full.stat()
            arquivos.append(
                {
                    "arquivo": str(rel).replace("\\", "/"),
                    "bytes": st.st_size,
                    "modificado_em": datetime.fromtimestamp(st.st_mtime, timezone.utc).strftime(
                        "%Y-%m-%dT%H:%M:%SZ"
                    ),
                }
            )
    return {"pasta_raiz": "50-pesquisas", "total": len(arquivos), "arquivos": arquivos}


def tool_ler_pesquisa(args: dict[str, Any]) -> dict[str, Any]:
    arquivo = args.get("arquivo", "")
    root, alvo = _resolver_seguro(arquivo, exigir_md=True)
    if not alvo.exists() or not alvo.is_file():
        raise VaultSecurityError(f"Arquivo nao encontrado: {arquivo}")
    raw = _ler_bytes_nofollow(alvo, MAX_BYTES)
    texto = raw.decode("utf-8")
    return {
        "arquivo": str(alvo.relative_to(root)).replace("\\", "/"),
        "bytes": len(raw),
        "conteudo": texto,
    }


def tool_salvar_pesquisa(args: dict[str, Any]) -> dict[str, Any]:
    arquivo = args.get("arquivo", "")
    conteudo = args.get("conteudo", "")
    modo = str(args.get("modo", "criar") or "criar").strip().lower()
    fontes = args.get("fontes") or []
    confirmar = bool(args.get("confirmar_sobrescrita", False))

    if not isinstance(conteudo, str) or not conteudo.strip():
        raise VaultSecurityError("conteudo deve ser uma string nao vazia.")
    conteudo = _normalizar_quebras(conteudo)
    if modo not in ("criar", "anexar", "sobrescrever"):
        raise VaultSecurityError("modo invalido. Use 'criar', 'anexar' ou 'sobrescrever'.")
    if not isinstance(fontes, list):
        raise VaultSecurityError("fontes deve ser uma lista de strings (URLs/referencias).")

    root, alvo = _resolver_seguro(arquivo, exigir_md=True)
    if not alvo.parent.exists():
        alvo.parent.mkdir(parents=True, exist_ok=True)
        # Revalida parent apos mkdir
        try:
            Path(os.path.realpath(alvo.parent)).relative_to(root)
        except ValueError as exc:
            raise VaultSecurityError("Diretorio pai escapa de 50-pesquisas/.") from exc

    sufixo_aplicado = False
    nofollow = getattr(os, "O_NOFOLLOW", 0)

    if modo == "criar":
        texto_final = _normalizar_frontmatter(conteudo, fontes)
        dados = texto_final.encode("utf-8")
        if len(dados) > MAX_BYTES:
            raise VaultSecurityError(f"Conteudo excede {MAX_BYTES} bytes ({len(dados)} bytes).")

        destino, sufixo_aplicado = _escolher_caminho_livre(root, alvo)
        flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | nofollow
        fd = os.open(str(destino), flags, 0o644)
        try:
            view = memoryview(dados)
            escrito = 0
            while escrito < len(dados):
                escrito += os.write(fd, view[escrito:])
        finally:
            os.close(fd)
        alvo_final = destino

    elif modo == "anexar":
        if alvo.exists():
            atual_txt = _normalizar_quebras(_ler_bytes_nofollow(alvo, MAX_BYTES).decode("utf-8"))
            bloco = f"\n\n---\n<!-- anexo: {_agora_iso()} | origem: hermes-research -->\n\n{conteudo.strip()}\n"
            texto_final = _normalizar_frontmatter(atual_txt.rstrip() + bloco, fontes)
            dados = texto_final.encode("utf-8")
            if len(dados) > MAX_BYTES:
                raise VaultSecurityError(
                    f"Arquivo resultante excederia {MAX_BYTES} bytes ({len(dados)} bytes)."
                )
            _escrever_atomico_nofollow(alvo, dados)
        else:
            texto_final = _normalizar_frontmatter(conteudo, fontes)
            dados = texto_final.encode("utf-8")
            if len(dados) > MAX_BYTES:
                raise VaultSecurityError(f"Conteudo excede {MAX_BYTES} bytes ({len(dados)} bytes).")
            fd = os.open(str(alvo), os.O_WRONLY | os.O_CREAT | os.O_EXCL | nofollow, 0o644)
            try:
                view = memoryview(dados)
                escrito = 0
                while escrito < len(dados):
                    escrito += os.write(fd, view[escrito:])
            finally:
                os.close(fd)
        alvo_final = alvo

    else:  # modo == "sobrescrever"
        if alvo.exists() and not confirmar:
            raise VaultSecurityError(
                "Sobrescrita bloqueada: arquivo ja existe. Use modo='criar' (gera sufixo incremental), "
                "modo='anexar', ou passe confirmar_sobrescrita=true."
            )
        texto_final = _normalizar_frontmatter(conteudo, fontes)
        dados = texto_final.encode("utf-8")
        if len(dados) > MAX_BYTES:
            raise VaultSecurityError(f"Conteudo excede {MAX_BYTES} bytes ({len(dados)} bytes).")
        _escrever_atomico_nofollow(alvo, dados)
        alvo_final = alvo

    rel_final = str(alvo_final.relative_to(root)).replace("\\", "/")
    return {
        "salvo_em": rel_final,
        "caminho_solicitado": str(alvo.relative_to(root)).replace("\\", "/"),
        "modo": modo,
        "sufixo_aplicado": sufixo_aplicado,
        "bytes": alvo_final.stat().st_size,
    }


TOOLS_SPEC = [
    {
        "name": "listar_pesquisas",
        "description": "Lista notas .md existentes em ~/vault-labmaker/50-pesquisas/.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "subpasta": {
                    "type": "string",
                    "description": "Subpasta relativa opcional dentro de 50-pesquisas/.",
                }
            },
            "additionalProperties": False,
        },
    },
    {
        "name": "ler_pesquisa",
        "description": "Le o conteudo de uma nota .md exclusivamente dentro de 50-pesquisas/.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "arquivo": {
                    "type": "string",
                    "description": "Caminho relativo do arquivo .md dentro de 50-pesquisas/.",
                }
            },
            "required": ["arquivo"],
            "additionalProperties": False,
        },
    },
    {
        "name": "salvar_pesquisa",
        "description": (
            "Salva uma nota .md exclusivamente dentro de 50-pesquisas/. "
            "No modo padrao ('criar'), nunca sobrescreve: se ja existir, salva com sufixo incremental (-2, -3...). "
            "Para atualizar arquivo existente, use modo='anexar' ou modo='sobrescrever' com confirmar_sobrescrita=true."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "arquivo": {
                    "type": "string",
                    "description": "Nome ou caminho relativo do arquivo .md (ex.: 'comparativo-monitores.md').",
                },
                "conteudo": {
                    "type": "string",
                    "description": "Conteudo Markdown da pesquisa (max 256 KiB).",
                },
                "modo": {
                    "type": "string",
                    "enum": ["criar", "anexar", "sobrescrever"],
                    "default": "criar",
                    "description": "criar (sufixo se existir), anexar (adiciona secao), ou sobrescrever (exige confirmar_sobrescrita=true).",
                },
                "fontes": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Lista opcional de URLs/fontes usadas na pesquisa.",
                },
                "confirmar_sobrescrita": {
                    "type": "boolean",
                    "default": False,
                    "description": "Obrigatorio true quando modo='sobrescrever' e o arquivo ja existe.",
                },
            },
            "required": ["arquivo", "conteudo"],
            "additionalProperties": False,
        },
    },
]

TOOL_HANDLERS = {
    "listar_pesquisas": tool_listar_pesquisas,
    "ler_pesquisa": tool_ler_pesquisa,
    "salvar_pesquisa": tool_salvar_pesquisa,
}


def _send(obj: dict[str, Any]) -> None:
    sys.stdout.write(json.dumps(obj, ensure_ascii=False) + "\n")
    sys.stdout.flush()


def _handle_request(req: dict[str, Any]) -> dict[str, Any] | None:
    method = req.get("method")
    req_id = req.get("id")
    params = req.get("params") or {}

    if req_id is None:
        # Notificacao (ex.: notifications/initialized) — sem resposta.
        return None

    if method == "initialize":
        client_version = params.get("protocolVersion", PROTOCOL_VERSION)
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "protocolVersion": client_version or PROTOCOL_VERSION,
                "capabilities": {"tools": {"listChanged": False}},
                "serverInfo": {"name": SERVER_NAME, "version": SERVER_VERSION},
            },
        }

    if method == "ping":
        return {"jsonrpc": "2.0", "id": req_id, "result": {}}

    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": req_id, "result": {"tools": TOOLS_SPEC}}

    if method == "tools/call":
        name = params.get("name")
        arguments = params.get("arguments") or {}
        handler = TOOL_HANDLERS.get(name)
        if not handler:
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "error": {"code": -32601, "message": f"Tool desconhecida: {name}"},
            }
        try:
            data = handler(arguments)
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "content": [{"type": "text", "text": json.dumps(data, ensure_ascii=False, indent=2)}],
                    "isError": False,
                },
            }
        except VaultSecurityError as exc:
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "content": [{"type": "text", "text": f"RECUSADO: {exc}"}],
                    "isError": True,
                },
            }
        except Exception as exc:  # pragma: no cover - fallback defensivo
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "content": [{"type": "text", "text": f"ERRO: {exc}"}],
                    "isError": True,
                },
            }

    return {
        "jsonrpc": "2.0",
        "id": req_id,
        "error": {"code": -32601, "message": f"Metodo nao suportado: {method}"},
    }


def main() -> int:
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            req = json.loads(line)
        except json.JSONDecodeError as exc:
            _send({"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": str(exc)}})
            continue
        resp = _handle_request(req)
        if resp is not None:
            _send(resp)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
