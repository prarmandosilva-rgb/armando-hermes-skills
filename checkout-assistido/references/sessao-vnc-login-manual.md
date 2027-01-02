# Sessão VNC de login manual (runner na VPS)

Receita para armar a janela noVNC em que o **usuário** faz login e resolve desafio anti-bot, sem que o agente toque em senha, cartão ou código.

## 1. Armar a sessão
```bash
~/ops/browser-session.sh status                      # brave/cdp/Xvfb/x11vnc/websockify
rm -f ~/.config/checkout-runner/vnc.pass ~/.config/checkout-runner/vnc.rfb   # rotaciona a senha
/home/armando/ops/checkout_client.py vnc start '' 'https://www.amazon.com.br/'
```
- Resposta esperada: `HTTP 200` com `vnc_pronto`, `vnc.html`, `ttl_seconds: 900`, `proxy_enabled`.
- A senha nova nasce no arquivo `~/.config/checkout-runner/vnc.pass` — ler de lá e enviar ao usuário no chat; **nunca** escolher senha no chat nem reaproveitar a anterior.
- Rotacionar antes de cada sessão não é zelo extra: o TTL expira e a sessão anterior pode ter ficado com senha conhecida.
- TTL de 15 min é curto. Se expirar no meio, basta chamar `vnc start` de novo — **login e cookies continuam no `brave-profile`**, nada se perde.

## 2. Confirmar que a rota está publicada (tailnet-only)
```bash
tailscale serve status          # precisa listar :6080 -> proxy 127.0.0.1:6080 (tailnet only)
ss -ltnp | grep -E '6080|5900|9222'   # websockify 127.0.0.1:6080, x11vnc 5900, brave 9222
curl -s -o /dev/null -w '%{http_code}\n' http://127.0.0.1:6080/vnc.html   # 200
```
- Nunca publicar pelo Funnel: é rota tailnet-only e o usuário abre no celular já conectado à tailnet.
- Testar a URL `https://<host>.tail35d5d5.ts.net:6080/vnc.html` **por curl na própria VPS costuma pendurar** — valide por `serve status` + `ss` + o `/vnc.html` em localhost, e entregue a URL do hostname tailnet ao usuário.

## 3. Abrir uma aba por loja (via CDP HTTP)
```bash
curl -s -X PUT 'http://127.0.0.1:9222/json/new?https%3A%2F%2Fshopee.com.br%2F'
curl -s http://127.0.0.1:9222/json/list   # id, type, url de cada aba
curl -s 'http://127.0.0.1:9222/json/close/<id>'   # fechar abas duplicadas
```
- A URL vai **percent-encoded** no query do `PUT`; URL crua com `://` costuma falhar.
- Cada `goto` pode criar aba extra (a loja redireciona para `/gz/account-verification`, `/verify/captcha`); listar e fechar duplicatas para a tela não virar bagunça no celular.

## 4. Inspecionar as abas sem VNC
O ambiente não tem `scrot`/`import`/módulo `websocket`, mas o **venv do runner tem Playwright**: `~/.local/share/checkout-runner/venv/bin/python` com `connect_over_cdp("http://127.0.0.1:9222")`.
- Sempre `try/except` em torno de `page.screenshot(...)` e timeout curto (`15000`) com `animations="disabled"`: página pesada (homepage da Amazon) **estoura o timeout de screenshot** mesmo estando carregada.
- Quando o screenshot falha, o estado real sai de `await page.evaluate("document.body.innerText.slice(0,400)")` — dá para dizer ao usuário se a página é homepage, login ou captcha.
- Screenshot serve para **você** conferir o que o usuário vê; nunca para vasculhar credencial na tela.

## 5. Desafio anti-bot em perfil frio é o esperado
Com perfil recém-criado/sem cookie, a loja bloqueia o navegador automatizado:
- `mercadolivre.com.br` → `/gz/account-verification` (tela "Para continuar, acesse sua conta" = tela de login).
- `shopee.com.br` → `/verify/captcha`.
Resolver isso é **trabalho do usuário na janela manual** — é exatamente o motivo de a sessão VNC existir. Não tentar furar o captcha por CDP, não recarregar em loop e não concluir que a loja "não funciona": resolvido uma vez, o cookie fica no `brave-profile` e o runner reaproveita.

## 6. O que dizer ao usuário ao entregar a janela
- URL + senha + janela de 15 min (e que rearmar não perde os logins).
- Estado verificado de cada aba (qual já é login, qual pede captcha).
- Que **nada ali pode cobrar**: o cartão só é acionado depois, no fluxo de aprovação do Telegram.
- Dica de usabilidade no celular: o noVNC tem teclado embutido (ícone de teclado) — digitar por ele, não pelo teclado virtual do celular.

## 7. Fechar o ciclo
Terminados os logins: encerrar a sessão VNC, confirmar que as sessões ficaram gravadas no `brave-profile`, e só então rodar o teste controlado (`prepare` → `fill` → `cancel`, sem finalizar compra).
