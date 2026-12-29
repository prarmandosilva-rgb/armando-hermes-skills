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

## 4. Tratamento de erros comuns
- **HTTP 503:** Brave (perfil Compras) fechado ou sem CDP ativo no `prof` → pedir para abrir e tentar novamente.
- **Dock do `prof` com um ícone só para os dois Braves:** a janela do perfil Compras precisa de identidade própria (`--class=` no `Exec` do atalho + `StartupWMClass`), senão o GNOME funde a janela do Compras com o Brave normal e a ativação cruza as duas. Antes de mexer no atalho, ler `references/apps-graficos-remotos.md` da skill `tailscale-ssh` (tem a receita e a validação). O atalho `~/.local/share/applications/brave-compras.desktop` no `prof` é quem carrega o `--user-data-dir` do perfil e o CDP `127.0.0.1:9222` — preservar esses dois flags em qualquer edição e fazer backup antes.
- **HTTP 404 / 410:** sessão expirada ou já encerrada → iniciar novo checkout.
- **HTTP 422 (Shopee):** sem cartão salvo válido ou `--force-new-card` solicitado → abortado fail-closed; nada cobrado.
- **Alerta `⚠️ ATENÇÃO: TOTAL MUDOU` no Telegram:** destacar para o usuário conferir frete/parcelamento antes de aprovar.

## 5. Runner hospedado na VPS (ciclo de vida sob demanda)

Quando o `checkout_runner` roda na VPS em vez do notebook `prof` (systemd user em `127.0.0.1:8900`, `/health` com `on_demand: true`):

- **Nada de navegador permanente:** Xvfb + Brave sobem por requisição (`/prepare-checkout`) e caem em `/cancel`, `/finalize` ou no TTL. Não existe "deixe a janela aberta" — sessão ociosa é encerrada sozinha.
- **Login e 2FA do usuário pelo noVNC**, com TTL curto e fail-closed (chamada sem credencial → `HTTP 401`). A rota é publicada **tailnet-only, nunca Funnel**, e o usuário abre no celular que já está na tailnet; terminado o login, encerra-se a sessão VNC.
- **Cartão e demais segredos no cofre cifrado da máquina**, cadastrados pelo usuário por SSH — nunca pelo chat (padrão em `arquitetura-padrao-vps` §2).
- **Proxy residencial desligado por padrão** (`proxies.json` modo `600`, todas as lojas desabilitadas): só habilitar quando o alvo bloquear o IP da VPS; a credencial entra por micro-proxy local, fora do `argv` do navegador.
- **O cliente resolve endereço e credencial do runner lendo o arquivo de ambiente do usuário, com precedência sobre o ambiente herdado** — mas um gateway já em execução continua com os valores antigos em memória, então reinicie-o em shell externo antes do teste ponta a ponta.

## Regras de segurança
- Nunca ler, imprimir ou pedir número/validade/CVV de cartão ou tokens.
- Nunca chamar `finalize` fora do fluxo de aprovação no Telegram.
- Sempre relatar o status final literal retornado pelo script.
