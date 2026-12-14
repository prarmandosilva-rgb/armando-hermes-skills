---
name: jev-triagem-lote
description: "Use when triaging Obsidian notes or research batches with Jev + executor_free."
version: 1.0.0
author: Hermes Agent
license: MIT
tags: [jev, obsidian, triagem, lote, freellmapi]
metadata:
  hermes:
    tags: [jev, obsidian, triagem, lote, freellmapi]
    related_skills: [obsidian, vault-labmaker, jev-model-routing]
---

# Triagem e Classificação em Lote (Jev + executor_free)

Classifica lotes de notas Markdown (ex.: `/home/armando/vault-labmaker`) ou itens JSONL de pesquisa em duas fases para economizar tokens e proteger arquivos originais:

1. **Decisor rápido (`~/.hermes/bin/jev ask`):** classifica `categoria`, `relevancia` (`0–10`) e `acao` (`ignorar`, `taggear`, `resumir_e_taggear`, `revisar_humano`).
2. **Processamento seletivo (`executor_free` = `freellmapi/auto` em `http://127.0.0.1:3001/v1`):** roda **apenas** nos itens aprovados pelo Jev (`acao` em `taggear` ou `resumir_e_taggear` e `relevancia >= limiar`). Itens `ignorar` não gastam chamadas de LLM.
3. **Proteção (`--dry-run` padrão):** nunca altera notas sem `--apply` explícito. No modo `--apply`, cria backup em `<vault>/.backups/<timestamp>/` antes de editar e pode rodar `/home/armando/labmaker/vault/indexar.sh` ao final para manter o Postgres sincronizado.

## Uso

```bash
# Simulação (padrão --dry-run) em 5 notas do vault
python3 ~/.hermes/skills/jev/jev-triagem-lote/scripts/triagem_lote.py \
  --source /home/armando/vault-labmaker \
  --limit 5 \
  --dry-run

# Aplicar alterações aprovadas com backup + reindexação do Postgres
python3 ~/.hermes/skills/jev/jev-triagem-lote/scripts/triagem_lote.py \
  --source /home/armando/vault-labmaker \
  --limit 5 \
  --apply \
  --reindex
```

### Opções principais

- `--perfil {obsidian,pesquisa,logs}`: perfil de triagem (padrão: `obsidian`).
  - `obsidian`: classifica notas Markdown/JSONL e gera `tags` + `resumo` (suporta `--apply` com backup e `--reindex`).
  - `pesquisa`: avalia aderência (`0–10`), `categoria` (`clinica_exame`, `farmacia`, `fornecedor_maker`, `irrelevante`) e `acao` (`descartar`, `extrair`); aprovados vão ao `executor_free` para extrair `nome`, `item_servico`, `preco`, `contato_whatsapp`, `endereco`.
  - `logs`: filtra ruído de contêineres, avalia `severidade` (`0–10`, limiar padrão `7.0`) e `componente` (`api`, `frontend`, `banco`, `rede`, `ruido`); alertas reais vão ao `executor_free` para gerar `diagnostico`, `impacto`, `proxima_acao`.
- `--source PATH`: diretório do vault (`.md`) ou arquivo `.jsonl` (`{"id", "content"}` / `{"id", "message"}`). Padrão: `/home/armando/vault-labmaker`.
- `--limit N`: limita a quantidade de itens no lote (padrão: `5`).
- `--min-rel N`: score mínimo (`0–10`) para acionar o `executor_free` (padrão: `5.0` em `obsidian`/`pesquisa`, `7.0` em `logs`).
- `--dry-run` (padrão) / `--apply`: `dry-run` apenas gera o relatório JSON em `~/.hermes/cache/scratch/` e imprime o JSON; `--apply` (exclusivo do perfil `obsidian`) faz backup e grava `tags` / `resumo`.
- `--reindex`: quando usado com `--apply` e houver arquivos alterados, executa `/home/armando/labmaker/vault/indexar.sh` ao final.
- `--out PATH`: caminho do relatório JSON (padrão: `~/.hermes/cache/scratch/triagem_<timestamp>.json`).

### Exemplos por perfil (`.jsonl`)

```bash
# Triagem de pesquisa (preços/contatos)
python3 ~/.hermes/skills/jev/jev-triagem-lote/scripts/triagem_lote.py \
  --perfil pesquisa --source /tmp/pesquisa.jsonl --limit 20 --dry-run

# Triagem de logs de contêineres (severidade >= 7)
python3 ~/.hermes/skills/jev/jev-triagem-lote/scripts/triagem_lote.py \
  --perfil logs --source /tmp/logs.jsonl --limit 50 --dry-run
```

## Regras operacionais

- Nunca rode `--apply` sem revisar primeiro a saída do `--dry-run`.
- Se o serviço local `freellmapi` (`127.0.0.1:3001`) estiver fora do ar, o script registra erro no item sem corromper o lote nem editar arquivos.
- Pastas ocultas e `.backups/` são ignoradas automaticamente na varredura do vault.
