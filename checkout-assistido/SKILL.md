---
name: checkout-assistido
description: "Use when preparing checkout or receiving purchase handoff."
version: 1.0.0
---

# checkout-assistido

Fluxo validado de compra assistida: o **usuário** seleciona item, variação e frete até a tela de checkout; o **Orquestrador (`default`)** assume para validar o total, preparar o pagamento e enviar para aprovação humana no **bot dedicado do Telegram**.

## Quando acionar
- Usuário pedir para preparar/fazer checkout de uma URL.
- Usuário encaminhar um handoff de compra do perfil `research` ou `saude`.

## 1. Validar entrada (obrigatório antes de rodar)
1. **Identificar a loja pela URL:**
   - `amazon.com.br` / `www.amazon.com.br` → `amazon`
   - `mercadolivre.com.br` / `www.mercadolivre.com.br` / `produto.mercadolivre.com.br` → `mercadolivre`
   - `shopee.com.br` / `www.shopee.com.br` → `shopee`
   - Domínio fora dessa lista → **parar** e avisar que não está na allowlist do runner.
2. **Exigir `teto_valor` explícito:** se o usuário não informou o teto em reais, **perguntar antes de chamar o script** (nunca assumir nem chutar teto).
3. **Opções:**
   - `--force-new-card`: repassar **somente** se o usuário pedir explicitamente (não suportado na Shopee — lá é apenas cartão salvo).
   - `--espera SEGUNDOS`: opcional (padrão `240`; a espera real é limitada pelo TTL da sessão com 20s de folga).
4. **Confirmar ponto de partida com o usuário:** item, variação e frete já selecionados na tela de checkout no Brave (perfil Compras) no notebook `prof`.

## 2. Checar saúde do runner antes de disparar
```bash
python3 ~/ops/checkout_client.py health
```
*(Para pré-voo completo incluindo token do bot, chats autorizados e envio de teste no Telegram: `python3 ~/ops/checkout_approval.py check`.)*
- Se não responder `HTTP 200`: parar e avisar (Tailscale/notebook `prof` ou `checkout-runner.service` offline).
- Se `has_active_session: true`: avisar que há sessão aberta e perguntar antes de prosseguir.
- **Shopee:** lembrar explicitamente que a **aba de checkout da Shopee precisa estar aberta** no Brave (Compras) — o runner reaproveita a aba existente sem recarregar (anti-bot) e usa **somente cartão salvo**.

## 3. Disparar o checkout com aprovação no Telegram
```bash
python3 ~/ops/checkout_approval.py checkout <store> "<url>" <teto_valor> [--force-new-card] [--espera SEGUNDOS]
```
Avisar o usuário ao iniciar:
- O resumo com os botões **`[Aprovar compra]` / `[Cancelar]`** vai para o **bot dedicado de checkout no Telegram**.
- **Desbloquear o cartão virtual** apenas se concordar com o valor/resumo antes de aprovar.
- **Rebloquear o cartão virtual** imediatamente após a confirmação (ou falha após aprovação).

## 4. Transição carrinho → checkout (automática no `prepare`)

O `prepare` **não para mais no carrinho**: ele clica no botão de continuar da loja e avança até a tela de pagamento antes de abrir a sessão. Por isso o usuário pode mandar só o **link do carrinho** (ou do produto) — não precisa navegar até o checkout ele mesmo.

A resposta do `prepare` traz `current_url` (onde o `fill` vai atuar) e `cart_transition` (`{attempted, advanced, from_url, to_url, reason}`). `advanced: false` com `reason` preenchido é transição falha de propósito, não runner quebrado — relatar literal. O avanço só dispara se a URL inicial for a do carrinho; URL já de checkout vem com `attempted: false`.

Seletores, URLs intermediárias de cada loja e o que ainda falta (Amazon com cartão salvo no `/spc`, Shopee exigindo item com checkbox marcado): `references/transicao-carrinho-checkout.md` — que também tem o ciclo de verificação pós-edição do runner.

## 5. Tratamento de erros comuns
- **HTTP 503:** Brave (perfil Compras) fechado ou sem CDP ativo no `prof` → pedir para abrir e tentar novamente.
- **Dock do `prof` com um ícone só para os dois Braves:** a janela do perfil Compras precisa de identidade própria (`--class=` no `Exec` do atalho + `StartupWMClass`), senão o GNOME funde a janela do Compras com o Brave normal e a ativação cruza as duas. Antes de mexer no atalho, ler `references/apps-graficos-remotos.md` da skill `tailscale-ssh` (tem a receita e a validação). O atalho `~/.local/share/applications/brave-compras.desktop` no `prof` é quem carrega o `--user-data-dir` do perfil e o CDP `127.0.0.1:9222` — preservar esses dois flags em qualquer edição e fazer backup antes.
- **HTTP 404 / 410:** sessão expirada ou já encerrada → iniciar novo checkout. Um `404` no `cancel` **logo após um `fill` que falhou** é o fail-closed já tendo destruído a sessão — esperado, não é um segundo erro.
- **HTTP 422 no `fill` (fail-closed, nada cobrado):** casos distintos — (a) **Shopee**: sem cartão salvo válido ou `--force-new-card` pedido quando não suportado; (b) **qualquer loja**: `nao foi possivel ler o total na tela` = não há item selecionado no checkout / a tela de total não carregou; (c) **Shopee anti-bot** (ver bullet próprio abaixo). O caso (b) é o esperado no **teste a seco** (`prepare → fill → cancel` sem item no carrinho) — **não** é bug nem falha do runner; só relatar literal e seguir para `cancel`.
- **Shopee bloqueada por anti-bot (sintoma: `reason: shopee_continue_not_found` + `fill` 422 fail-closed, com item marcado e cartão salvo):** ao abrir `/cart` do IP da VPS, a Shopee redireciona (~16 s após carregar) para `shopee.com.br/verify/captcha?...&scene=crawler_item` e depois `/verify/traffic`, antes de qualquer elemento de carrinho existir no DOM. Não é item desmarcado nem seletor desatualizado — é o anti-bot recusando o IP. **Diagnóstico:** não presumir; provar inspecionando a URL — abrir a aba da Shopee (`checkout_client.py vnc start '' '<url>'`) e inspecionar a aba existente por CDP/Playwright (comprimento do `body.innerText` e URL final), sem recarregar (recarregar redispara o captcha). Receita pronta: `references/transicao-carrinho-checkout.md`. **Não** tentar burlar (é bloqueio de IP, não de credencial): a saída correta é **Shopee manual/assistida via `/vnc`** (o usuário resolve o captcha na hora) ou reavaliar **proxy residencial** (`proxies.json`, hoje `enabled: false`). Receita de probe e leitura: `references/transicao-carrinho-checkout.md`.
- **Alerta `⚠️ ATENÇÃO: TOTAL MUDOU` no Telegram:** destacar para o usuário conferir frete/parcelamento antes de aprovar.

## 6. Runner hospedado na VPS (ciclo de vida sob demanda)

Quando o `checkout_runner` roda na VPS em vez do notebook `prof` (systemd user em `127.0.0.1:8900`, `/health` com `on_demand: true`):

- **Nada de navegador permanente:** Xvfb + Brave sobem por requisição (`/prepare-checkout`) e caem em `/cancel`, `/finalize` ou no TTL. Não existe "deixe a janela aberta" — sessão ociosa é encerrada sozinha.
- **Login e 2FA do usuário pelo noVNC**, com TTL curto e fail-closed (chamada sem credencial → `HTTP 401`). A rota é publicada **tailnet-only, nunca Funnel**, e o usuário abre no celular que já está na tailnet; terminado o login, encerra-se a sessão VNC. Receita completa (rotacionar senha, abrir uma aba por loja por CDP, inspecionar as abas por Playwright, captcha/`account-verification` esperados em perfil frio): `references/sessao-vnc-login-manual.md`.
- **Cartão e demais segredos no cofre cifrado da máquina**, cadastrados pelo usuário por SSH — nunca pelo chat (padrão em `arquitetura-padrao-vps` §2).
- **Proxy residencial desligado por padrão** (`proxies.json` modo `600`, todas as lojas desabilitadas): só habilitar quando o alvo bloquear o IP da VPS; a credencial entra por micro-proxy local, fora do `argv` do navegador.
- **O cliente resolve endereço e credencial do runner lendo o arquivo de ambiente do usuário, com precedência sobre o ambiente herdado** — mas um gateway já em execução continua com os valores antigos em memória, então reinicie-o em shell externo antes do teste ponta a ponta.

## 7. Editar o `checkout_runner.py`

**Nunca inserir função auxiliar imediatamente acima de um decorator de rota.** Colar um `async def _helper(...)` logo antes de `@app.post("/prepare-checkout", ...)` faz o decorator grudar no helper e a rota some do FastAPI — sem nenhum erro de sintaxe. Depois de qualquer patch nessa vizinhança, reler o trecho para confirmar que o `@app.post` continua imediatamente acima do handler.

Ciclo de verificação obrigatório após editar:
```bash
./venv/bin/python -m py_compile checkout_runner.py
./venv/bin/python test_shopee_unit.py        # rodar o arquivo direto; o venv do runner não tem pytest
systemctl --user restart checkout-runner.service
python3 ~/ops/checkout_client.py health
```
Só fechar o ciclo quando `health` voltar `HTTP 200` com `has_active_session: false`, `on_demand: true`, `vnc_active: false`. Teste a seco da API: `prepare` → `fill` → `cancel` (nunca `finalize`), sessão encerrada em `finally`.

## Regras de segurança
- Nunca ler, imprimir ou pedir número/validade/CVV de cartão ou tokens.
- Nunca chamar `finalize` fora do fluxo de aprovação no Telegram.
- Sempre relatar o status final literal retornado pelo script.
