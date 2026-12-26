---
name: codebase-memory
description: "Use ao investigar o backend. Consulte o grafo antes de ler."
version: 1.0.0
author: Hermes Agent
license: MIT
tags: [custo, tokens, backend, codebase-memory, mcp, grafo]
metadata:
  hermes:
    tags: [custo, tokens, backend, codebase-memory, mcp, grafo]
    related_skills: [defuddle, labmaker-ops]
---

# codebase-memory — o grafo antes do arquivo

## When to Use

- Vou **localizar** uma função, rota, classe ou arquivo no `/home/armando/backend`.
- Vou **entender** quem chama quem, o impacto de uma mudança, ou a arquitetura.
- Antes de abrir um arquivo grande só para achar uma coisa dentro dele.

Regra: **o grafo responde primeiro; o arquivo se lê depois, só o trecho.**

## Por que economiza

Ler 5 arquivos inteiros para achar 1 função despeja milhares de tokens no
contexto. O MCP indexa o repo uma vez e consulta um banco **local** (sem gastar
LLM na busca). Ele devolve símbolo, arquivo, linha e vizinhos — não o arquivo
todo. O custo de token só aparece quando você lê o trecho que interessa.

## Projeto indexado

- `list_projects` → **`home-armando-backend`** (`/home/armando/backend`, branch `main`).
- Se o `index_status` acusar atraso ou o código já ter mudado, **reindexar**
  (`index_repository`) antes de confiar no grafo.

## Ferramentas (19, deferred — só entram no contexto quando chamadas)

| Objetivo | Ferramenta |
|---|---|
| Achar símbolo por nome/texto/semântica | `search_graph` (ex.: `query`, `name_pattern`, `qn_pattern`) |
| Busca de texto ranqueada com preview | `search_code` (`mode=compact` por padrão; `full` só quando precisa) |
| Estrutura de um arquivo (sem ler o conteúdo) | `get_file_outline` |
| Ler **só** um símbolo | `get_code_snippet` (usar `qn` do `search_graph`) |
| Quem chama / é chamado / fluxo de dado | `trace_path` (`direction`, `depth`, `mode`) |
| Impacto de um diff (git) | `detect_changes` |
| Arquitetura, grafos, Cypher | `get_architecture`, `query_graph` |
| Saúde do índice | `list_projects`, `index_status`, `check_index_coverage` |

**Fluxo típico:** `search_graph` → pego o `qn` → `get_code_snippet` → se preciso
de contexto, `trace_path`. Quase nunca é preciso `read_file` num arquivo inteiro.

## Pitfalls

- **`trace_path`/`search_graph` sem `project`** — sempre passar `project`
  (`home-armando-backend`); o nome não é adivinhado.
- **Resultado desatualizado** — o índice é um **retrato**, não o repo ao vivo. Em
  branch diferente de `main`, ou após commits, confirmar com
  `index_status`/`source max_lines` e reler o trecho antes de editar.
- **`search_code mode=full` infla** — começa em `compact`; só sobe para `full`
  quando o preview curto não bastar.
- **Confiar no grafo para escrever código** — o grafo **localiza**; a verdade de
  conteúdo continua sendo o arquivo no worktree. Editar sempre no worktree, nunca
  no `backend/` de produção.
- **Superestimar cobertura pelo `status: ready`** — `index_status` também reporta
  `not_indexed`, `unresolved_calls`, `watch`, `cross_repo` e `doc_links` além de
  `parse_partial`/`parse_unusable`. Confira esses campos antes de afirmar que um
  símbolo ou chamada não existe; com `watch: false`, o índice não atualiza sozinho.
