---
name: browser-use
description: Use when a page needs JS, login, or clicks to be read.
---

# Browser Use

Automação de navegador real para páginas que exigem JavaScript, sessão
autenticada, formulários ou múltiplos cliques.

Sem repositório upstream próprio: é skill local, base do navegador do Hermes
(`browser_exec`). Referências úteis de navegação confiável:
- https://github.com/browser-use/browser-use
- https://playwright.dev/python/docs/intro

## Ciclo

1. Abrir a URL e aguardar a rede ociosa.
2. Inspecionar estado (`document.title`, presença de formulário/login).
3. Interagir: preencher, clicar, esperar seletor específico — nunca `sleep` fixo
   como estratégia principal.
4. Extrair do DOM renderizado; se necessário, screenshot e leitura visual.
5. Confirmar no próprio navegador antes de reportar.

## Regras

- **Nunca** digitar senha, 2FA ou cartão; usar o cofre de credenciais.
- CAPTCHA/bot wall: parar e informar o usuário.
- Um passo por vez quando há dependência; batch só para ações independentes.
- Fechar abas órfãs e não deixar sessão logada pendurada.
- Preferir API/extração simples quando a página é estática.

## Depuração

- Página em branco → erro de console e status HTTP.
- Elemento não encontrado → listar candidatos por texto antes de chutar seletor.
- Ação "não funcionou" → screenshot + DOM antes de nova tentativa.
