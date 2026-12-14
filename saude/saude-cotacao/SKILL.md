---
name: saude-cotacao
description: "Use when quoting pharmacies, labs or clinics via WhatsApp (saude-cotacao API 127.0.0.1:8787)."
version: 1.0.0
---

# saude-cotacao (WhatsApp + Cotações)

Serviço local isolado em `/home/armando/saude-cotacao`:
- **API FastAPI + SQLite:** `http://127.0.0.1:8787`
- **Bridge WhatsApp (Baileys):** `http://127.0.0.1:3070`

## 1. Verificar se está no ar

```bash
curl -s http://127.0.0.1:8787/health
curl -s http://127.0.0.1:3070/status
```

Se não responderem, iniciar em background:
- Bridge (precisa rodar dentro de `wa-bridge/` para usar `wa-auth/`):
  `cd /home/armando/saude-cotacao/wa-bridge && nohup node index.js > ../data/bridge.log 2>&1 &`
- API:
  `cd /home/armando/saude-cotacao && nohup .venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8787 > data/api.log 2>&1 &`

## 2. Buscar e filtrar fornecedores (jev-triagem-lote --perfil pesquisa)

Quando houver resultados brutos de busca (`web_search` ou Decodo) salvos em `.jsonl` no `scratch`:

1. Filtrar ruído com Jev e extrair contatos estruturados via `executor_free`:
```bash
python3 ~/.hermes/profiles/saude/skills/jev-triagem-lote/scripts/triagem_lote.py \
  --perfil pesquisa --source /caminho/busca.jsonl --limit 15 --dry-run
```
2. Gerar e revisar o **preview** do payload para `/cotacoes` (normaliza celulares BR `55 + DDD + dígitos`, 12–13 dígitos, e descarta fixos/inválidos):
```bash
python3 ~/.hermes/profiles/saude/skills/saude-cotacao/scripts/pesquisa_para_cotacao.py \
  --report /caminho/triagem_YYYYMMDD_HHMMSS.json \
  --categoria clinica_exame \
  --titulo "Exame EEG em Itajaí" \
  --cidade "Itajaí/SC" \
  --mensagem "Olá! Gostaria de cotar valor e horários para exame EEG."
```
3. Somente após confirmação explícita do usuário no Telegram, enviar com `--send`.

## 3. Criar uma cotação (envia WhatsApp para vários fornecedores)

```bash
curl -s -X POST http://127.0.0.1:8787/cotacoes \
  -H "Content-Type: application/json" \
  -d '{
    "titulo": "Nome do remédio ou exame",
    "mensagem": "Olá! Gostaria de cotar ...",
    "fornecedores": [
      {"nome": "Farmácia X", "telefone": "5547999999999"}
    ]
  }'
```

## 3. Consultar cotações e respostas

- Listar todas: `curl -s http://127.0.0.1:8787/cotacoes`
- Detalhar uma: `curl -s http://127.0.0.1:8787/cotacoes/{id}`

## 4. Enviar mensagem avulsa no WhatsApp

```bash
curl -s -X POST http://127.0.0.1:8787/whatsapp/enqueue \
  -H "Content-Type: application/json" \
  -d '{"phone": "5547999999999", "text": "Mensagem aqui"}'
```
(`fornecedor_id` é opcional).

## Regras
- Nunca exponha tokens, `.env` ou dados técnicos internos ao Armando; responda sempre em linguagem simples e direta.
- Telefones no Brasil: formato `55` + DDD + número (somente dígitos).
