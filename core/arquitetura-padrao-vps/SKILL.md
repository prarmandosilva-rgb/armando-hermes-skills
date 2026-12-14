---
name: arquitetura-padrao-vps
description: "Use when building any new automation, script, cron or agent profile on this VPS."
version: 1.0.0
---

# Arquitetura Padrão Obrigatória da VPS

Toda nova automação, script, cron ou perfil de agente criado nesta VPS deve seguir obrigatoriamente este padrão de custo, segurança e entrega.

## 1. Padrão de Fluxo (Custo Zero Primeiro)

1. **Portão de Triagem (Jev):**
   - Toda automação de leitura, triagem, logs ou pesquisa em lote deve passar primeiro pelo Jev (`jev ask` ou `triagem_lote.py --perfil <perfil>`) para descartar ruído antes de acionar qualquer LLM.
   - Se não houver itens suspeitos/relevantes (ex.: monitor de logs sem erros), encerrar imediatamente com saída `0` sem chamar Jev nem LLM.

2. **Execução Gratuita (`executor_free`) antes de modelo pago:**
   - Geração de texto, extração de JSON ou código mecânico deve tentar primeiro o roteador local gratuito:
     - **Endpoint:** `http://127.0.0.1:3001/v1` (`freellmapi-freellmapi-1`)
     - **Modelo:** `"auto"`
     - **Política de falha:** timeout de `35s` por tentativa com `1` retry (máx. `70s` por item).
   - **Escalonamento pago (OpenRouter):** somente após `2` falhas do `executor_free` ou quando a tarefa exigir raciocínio complexo / risco alto:
     1. `deepseek-v4.1-flash-1017`
     2. `google/gemini-4-hydrogen` (ou `opus-5.5` apenas para raciocínio profundo).

## 2. Padrão de Segurança e Entrega

1. **`--dry-run` como padrão:**
   - Todo script que altera arquivos, notas, bancos ou configurações deve rodar em `--dry-run` por padrão.
   - Gravações exigem `--apply` explícito e **backup automático prévio** (ex.: `.backups/<timestamp>/` ou `scratch/*.bak`).

2. **Aprovação humana para efeitos externos:**
   - Disparos de WhatsApp, webhooks, commits/pushes ou alterações em produção exigem flag explícita (ex.: `--send`) **após** preview e aprovação humana.

3. **Isolamento de rede local:**
   - Serviços locais (APIs, bridges, roteadores) devem escutar exclusivamente em `127.0.0.1` (nunca `0.0.0.0` sem necessidade explícita).

4. **Rito obrigatório de mudança:**
   1. Auditoria somente leitura.
   2. Plano Antes / Depois apresentado ao usuário.
   3. Aprovação explícita no chat.
   4. Execução com backup prévio.
   5. Teste validado em `--dry-run` (e `curl` / `lint` quando aplicável).

5. **Segredos nunca em repositório/vault:**
   - Chaves, tokens e senhas nunca vão para o Obsidian/vault ou arquivos `.md` versionáveis.
