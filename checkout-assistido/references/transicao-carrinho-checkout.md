# Transicao carrinho -> checkout no `checkout_runner.py`

Profundidade para quem edita o runner ou depura um `prepare`/`fill` que nao avancou de tela.

## Comportamento atual do `prepare`

`prepare-checkout` nao para mais no carrinho: depois de abrir a pagina, chama
`_advance_cart_to_checkout(profile, page)` e so entao cria a sessao. A resposta traz
dois campos novos, e e por eles que se le o resultado da transicao:

- `current_url` — URL final (a que o `fill` vai encontrar).
- `cart_transition` — `{attempted, advanced, from_url, to_url, reason?}`.

Regra de leitura: `cart_transition.advanced: false` com `reason` preenchido significa
que a transicao falhou de proposito e **nao** que o runner quebrou. `reason` nomeia a
causa (`ml_continue_not_found`, `amazon_proceed_not_found`, `shopee_cart_stayed_on_cart`,
`shopee_continue_not_found`). Relatar literal.

O avanco so dispara quando a URL inicial casa com o carrinho da loja (`/gz/cart` para
Mercado Livre, `/gp/cart` para Amazon, path `/cart` para Shopee). Se o usuario ja mandar
a URL da tela de checkout, `attempted` vem `false` e nada e clicado — o runner nao
"volta" para o carrinho.

## Passo-a-passo por loja (verificado)

- **Mercado Livre** — carrinho `/gz/cart/v2`: clicar `a:has-text('Continuar'):visible`.
  Vai primeiro para `/gz/checkout/cart/v2/buy?cho_id=...` e so depois para
  `/checkout/review/summary`, que e a tela com o total (`button#confirm_purchase_button`
  "Pagar e finalizar"). O `advanced: true` dispara na saida do `/gz/cart`, ou seja, ainda
  no salto intermediario: se o `fill` reclamar `nao foi possivel ler o total na tela`
  logo apos um `prepare` bem-sucedido, a pagina provavelmente ainda esta no `buy`, nao no
  `review/summary`. Aguardar a URL conter `/checkout/review/summary` antes de contar a
  transicao por concluida.
- **Amazon** — carrinho `/gp/cart/view.html`: clicar `input[name='proceedToRetailCheckout']`.
  Passa por `/checkout/entry/cart?...` e assenta em `/checkout/p/p-<id>/spc?...`. Nessa
  tela o pedido ja aparece resumido (itens, frete, total) e o pagamento vem com **cartao
  salvo** — nao existe formulario `addCreditCardNumber` para o `fill` preencher, entao ele
  estoura `TimeoutError` e a sessao e destruida pelo fail-closed (o `cancel` seguinte
  devolve `HTTP 404`, o que e esperado, nao um segundo bug). Suporte a cartao salvo no
  `/spc` (mesmo modelo da Shopee) ou clique em *Alterar/Adicionar cartao* antes de preencher.
- **Shopee** — carrinho `/cart`: botao `button.shopee-button-solid:has-text('Continuar')`.
  **O clique nao navega se nenhum item estiver com o checkbox marcado** — a pagina fica em
  `/cart` e o `reason` sai `shopee_continue_not_found` / `shopee_cart_stayed_on_cart`.
  O runner **nao** marca checkbox sozinho (marcaria item que o usuario nao escolheu); quem
  seleciona o item e o usuario, antes ou pelo noVNC.

### Shopee: `shopee_continue_not_found` com item marcado = anti-bot, nao checkbox

Mesmo sintoma (`reason` de continue-not-found + `fill` 422), causa diferente: o anti-bot
da Shopee redireciona o IP da VPS. Cronologia observada por probe CDP: a pagina hidrata
(`body.innerText` chega a ~1000 chars), e ~2 s depois a URL vira
`shopee.com.br/verify/captcha?...&scene=crawler_item`, seguida de `/verify/traffic` —
so entao o DOM volta ao esqueleto (so rodape/skip-link, `checked: []`). Ou seja, a
ausencia do botao **nao** prova que o item esta desmarcado; prova que a pagina foi
interceptada antes de renderizar o carrinho.

Diagnostico (nunca presuma do `reason` sozinho): armar a janela (ver
`references/sessao-vnc-login-manual.md` §1-3), abrir a aba da Shopee por CDP e inspecionar
com o Playwright do venv do runner:

```bash
/home/armando/ops/checkout_client.py vnc start '' 'https://shopee.com.br/cart'
# inspecionar a aba existente (nao recarregar — recarregar redispara o captcha):
~/.local/share/checkout-runner/venv/bin/python - <<'PY'
import asyncio
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        b = await p.chromium.connect_over_cdp("http://127.0.0.1:9222")
        pg = b.contexts[0].pages[-1]
        for i in range(20):                      # poll de hidratacao, sem sleep fixo unico
            txt = await pg.evaluate("document.body.innerText.length")
            if txt > 100: break
            await asyncio.sleep(2)
        print("URL:", pg.url, "| innerText:", txt)
asyncio.run(main())
PY
```

O probe **reusa a aba ja aberta** (recarregar dispara o captcha de novo), polla a
hidratacao e imprime a URL final junto com `innerText`. Se a URL contiver `verify/captcha`
ou `verify/traffic`, esta confirmado anti-bot.

Em caso afirmativo **nao** insistir no `prepare/fill` — clique nao atravessa captcha, e
nao ha o que corrigir no runner. Saida correta: compra **assistida via `/vnc`** (usuario
resolve o captcha na hora) ou habilitar **proxy residencial** para a Shopee
(`proxies.json`, hoje desabilitado por padrao).

## Como esperar o elemento em pagina com React/hydration

`page.locator(...)` pode existir no DOM antes de ficar visivel. Envolver o `wait_for` em
`try/except Exception: pass` e checar `count()` depois — o `wait_for` aqui e so um
amortecador de corrida, nao um gate:

```python
btn = page.locator("a:has-text('Continuar'):visible").first
try:
    await btn.wait_for(state="visible", timeout=12000)
except Exception:
    pass
if await btn.count() > 0:
    await btn.click()
```

Evitar `await asyncio.sleep(N)` fixo como unica espera (um `sleep(4)` antes de procurar o
botao da Shopee fazia o `count()` zerar); pollar a URL num loop curto e mais robusto.

## Editar o runner sem quebrar a rota

- **Nunca inserir funcao auxiliar imediatamente acima de um decorator de rota.**
  Colar um `async def _helper(...)` logo antes de `@app.post("/prepare-checkout", ...)`
  faz o decorator grudar no helper e a rota some do FastAPI — o `prepare` deixa de existir
  sem erro de sintaxe. Colocar a funcao **antes** da linha do decorator e, depois de
  qualquer patch nessa vizinhanca, reler o trecho para confirmar que o `@app.post` continua
  imediatamente acima de `async def prepare_checkout`.
- **Ciclo de verificacao depois de editar:**
  ```bash
  ./venv/bin/python -m py_compile checkout_runner.py
  ./venv/bin/python test_shopee_unit.py        # rodar o arquivo direto; o venv do runner nao tem pytest
  systemctl --user restart checkout-runner.service
  python3 ~/ops/checkout_client.py health
  ```
  `health` tem que voltar `HTTP 200` com `has_active_session: false`, `on_demand: true`,
  `vnc_active: false` antes de considerar o ciclo fechado.

## Teste a seco pela API

`prepare <store> <url> <teto>` -> `fill <session_id>` -> `cancel <session_id>`, sem
`finalize`. Sessao sempre encerrada no `finally`. `422` no `fill` com
`nao foi possivel ler o total na tela (fail-closed)` **e o resultado esperado** quando nao
ha item/checkout montado — nao e bug do runner; relatar literal e seguir para `cancel`.

Antes de atribuir o `422` a "sem item", descartar anti-bot na Shopee (secao acima):
item marcado + anti-bot produzem exatamente o mesmo `422`.
