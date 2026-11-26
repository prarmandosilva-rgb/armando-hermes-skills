---
name: agent-reach
description: Use when a task needs APIs or tools beyond the local shell.
---

# Agent Reach

Ampliar o alcance do agente: ir além do shell local para APIs, serviços
conectados, MCP servers e ferramentas sob demanda — com consentimento e rastro.

## Procedimento

1. **Mapear a necessidade** — qual dado falta e onde ele vive (API, conta
   conectada, arquivo remoto, site).
2. **Procurar a ferramenta antes de improvisar** — `tool_search` para ferramentas
   diferidas e conectores de conta; nada de scraping quando existe API.
3. **Checar credencial** — se exige login/2FA, usar o cofre; nunca digitar senha
   ou pedir senha no chat.
4. **Declarar a ação** — dizer o que vai consultar e obter consentimento quando
   envolver conta pessoal do usuário.
5. **Executar com escopo mínimo** — leitura por padrão; escrita só com aprovação.
6. **Verificar** — reler o alvo após qualquer escrita antes de afirmar sucesso.

## Regras

- Acesso a e-mail, calendário, drive ou repositório **nunca** é silencioso.
- Rate limit: respeitar 429, backoff exponencial, sem paralelismo agressivo.
- Registrar endpoint, parâmetros e resultado para reprodutibilidade.

## Anti-padrões

- Raspar HTML de um serviço que tem API.
- Pedir ao usuário para colar token no chat.
- Assumir que a escrita funcionou sem ler de volta.
