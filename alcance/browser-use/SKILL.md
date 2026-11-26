---
name: browser-use
description: Use when a page needs JS, login, or clicks to be read.
---

# Browser Use

Automação de navegador real para páginas que exigem JavaScript, sessão
autenticada, formulários ou múltiplos cliques.

## Ciclo

1. Abrir a URL e aguardar o carregamento da rede ociosa.
2. Inspecionar o estado (`document.title`, presença de formulário/login).
3. Interagir: preencher, clicar, esperar seletor específico — nunca `sleep` fixo
   como estratégia principal.
4. Extrair do DOM já renderizado; se necessário, tirar screenshot e ler a imagem.
5. Confirmar o resultado no próprio navegador antes de reportar.

## Regras

- **Nunca** digitar senha, código 2FA ou cartão; usar o cofre de credenciais.
- Diante de CAPTCHA/bot wall: parar e informar o usuário.
- Um passo por vez quando há dependência; batch só para ações independentes.
- Fechar abas órfãs e não deixar sessão logada pendurada.
- Preferir API/extração simples quando a página é estática.

## Depuração

- Página em branco → conferir erro de console e status HTTP.
- Elemento não encontrado → listar candidatos por texto antes de chutar seletor.
- Ação "não funcionou" → screenshot + DOM antes de nova tentativa.
