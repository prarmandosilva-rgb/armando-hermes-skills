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

## Instalação na VPS (Playwright + Chromium)

Venv dedicado — **nunca** instalar no `.venv` do projeto hospedado: as deps do
Playwright entram no runtime de produção.

```bash
/usr/bin/python3.12 -m venv ~/.hermes/browser-venv
~/.hermes/browser-venv/bin/pip install playwright
~/.hermes/browser-venv/bin/playwright install --with-deps chromium
```

Pitfalls que custam tempo:

- `--with-deps` chama apt e passa fácil dos 600 s do foreground — disparar com
  `background=true, notify_on_complete=true` e seguir a vida.
- O pacote completo custa ~880 MB (chromium 414 M + headless-shell 282 M +
  ffmpeg + venv 181 M), ~3 pontos de `df` — medir disco antes, porque o projeto
  trava build em 90%.
- Uso headless só precisa de `chromium_headless_shell`; apagar
  `~/.cache/ms-playwright/chromium-*` devolve ~414 MB sem quebrar nada.
- Medir `free -h` antes: 300–500 Mi por instância e VPS pequena costuma ter ~2 Gi
  disponíveis — **uma instância por vez**, nunca em paralelo com `docker build`.
- Sempre `browser.close()`; processo órfão segura RAM até reiniciar.

Caminhos: `/home/armando/.hermes/browser-venv/bin/{python,playwright}`,
browsers em `~/.cache/ms-playwright/`.

### Qual caminho usar

- **`browser_exec` (padrão, interativo):** navegação passo a passo, cliques,
  formulários e inspeção visual; `capture_screenshot()` já anexa a imagem ao
  contexto e `close_tab()` fecha a aba ao terminar. Preferir este caminho.
- **`~/.hermes/browser-venv` (Playwright):** scripts de QA repetíveis (desktop +
  mobile, candidato vs. produção) e rotas que exigem `extra_http_headers`
  (ex.: `cf-access-authenticated-user-email`). Também é o fallback quando
  `browser_exec` estiver `--skip-browser`.

```python
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b = p.chromium.launch(headless=True, args=["--no-sandbox"])
    pg = b.new_page()
    r = pg.goto("https://exemplo.com", wait_until="load", timeout=30000)
    print(r.status, pg.title())
    b.close()
```

Smoke test: `https://example.com` → 200, título **contendo** "Example Domain".
Não espere
`h1` genérico para validar — a página de exemplo muda de markup; validar por
`status` + `title` + presença de texto no body.

## QA de interface — medir, não opinar

Antes de dizer que uma tela "ficou melhor", extraia números; screenshot é para o
usuário, número é para o parecer.

```python
# overflow horizontal no mobile (a quebra clássica de flex)
pg.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
# iframe com altura fixa: h << scroll = documento cortado
pg.evaluate("""() => { const f = document.querySelector('iframe');
  const r = f.getBoundingClientRect();
  return {h: Math.round(r.height), scroll: f.contentDocument.documentElement.scrollHeight}; }""")
```

- **Esperar a ausência do indicador, não o tamanho do body.** Loop com
  `while "gerando" in body` e teto de tempo; cortar por `len(body) > N` encerra
  cedo porque o próprio texto da página contém a palavra-chave buscada.
- **Fechar a aba não cancela um POST já enviado** — o trabalho termina no
  servidor e grava. Conferir no backend antes de repetir a ação, senão o teste
  duplica dados e esconde o bug de idempotência que se queria achar.
- **Header de identidade/tenant não passa pelo navegador nativo:** usar
  `new_context(extra_http_headers={...})` no Playwright. Sem isso a página
  responde "acesso negado" e parece bug de app.
- **Repetir o mesmo script contra o ambiente candidato e o de produção** e
  comparar os números par a par; um único ambiente só prova que algo renderiza.

## Ciclo

1. Abrir a URL e aguardar a rede ociosa.
2. Inspecionar estado (`document.title`, presença de formulário/login).
3. Interagir: preencher, clicar, esperar seletor específico — nunca `sleep` fixo
   como estratégia principal.
4. Extrair do DOM renderizado; se necessário, screenshot e leitura visual.
5. Confirmar no próprio navegador antes de reportar.

## Regras

- **Nunca** digitar senha, 2FA ou cartão; usar o cofre de credenciais. Em automação autenticada ou de pagamento, usar sempre `--user-data-dir` temporário isolado (nunca o perfil pessoal do usuário).
- CAPTCHA/bot wall: parar e informar o usuário. Se o fluxo entrar em loop anti-robô ou ocultar etapas de 2FA (ex.: escolha SMS/e-mail) fazendo parecer erro de conta, peça para testar o mesmo login em navegador real instalado no host antes de concluir que o cadastro está errado.
- Rota temporária de inspeção DOM (somente-leitura/zero-knowledge, sem `input.value`, cookies ou storage) deve ser removida ao pausar ou encerrar a calibragem, com verificação de `HTTP 404` no serviço ativo.
- Um passo por vez quando há dependência; batch só para ações independentes.
- Fechar abas órfãs, cancelar sessões de navegador ociosas para liberar RAM e não deixar sessão logada pendurada.
- **CDP local em perfil dedicado (`connect_over_cdp`):** mantenha a porta de debug presa exclusivamente em `127.0.0.1` (sem `--remote-allow-origins=*`, `socat` ou exposição via rede), valide URL/porta de forma *fail-closed* (capturando `ValueError` em `parsed.port` para evitar traceback), abra uma aba própria por sessão e feche **só** essa aba no teardown e em falhas de `page.goto()` — nunca feche o navegador/perfil do usuário. Capture falha de conexão CDP (`ECONNREFUSED` quando o navegador dedicado está fechado) no endpoint de entrada para responder `HTTP 503` com instrução clara em vez de deixar escapar `HTTP 500` genérico, e valide o fluxo com o navegador fechado ao menos uma vez. Em testes e2e que criam `--user-data-dir` temporário com `mkdtemp`, remova o diretório no `tearDown` após `terminate()`/`wait()`/`kill()`. Em inspeção de página ou árvore de acessibilidade (`Accessibility.getFullAXTree`), isole a saída em `[sess.page]` (não enumere `context.pages`) e nunca emita `value` de campos.
- **Atalho `.desktop` no Linux (Zorin/FreeDesktop):** não use `%h` em `Exec=` para `--user-data-dir` — o desktop launcher não expande `%h` (o navegador recebe `/.local/share/...` e perde a persistência do login). Use sempre caminho absoluto e crie o diretório com `chmod 700` antes de abrir; confirme via `pgrep -a` que o processo subiu com o caminho esperado.
- Preferir API/extração simples quando a página é estática.

## Depuração

- Página em branco → erro de console e status HTTP.
- Elemento não encontrado → listar candidatos por texto antes de chutar seletor.
- Formulário com múltiplos iframes cross-origin (ex.: SDKs de pagamento) → inspecionar `frames` e estrutura (host, `id`, `placeholder`, contagem — nunca `input.value`) e mapear o seletor de iframe **por campo** com fallback para a página principal; assumir um único container iframe deixa de fora campos divididos em frames separados ou mantidos no DOM principal (ex.: titular, documento).
- Checkout *fail-closed* (total ilegível / HTTP 422) → confirmar que a sessão foi aberta na URL de pagamento/resumo onde o total e os campos do cartão estão renderizados (nunca na página inicial da loja) e que não há abas duplicadas/vazias do mesmo domínio abertas no perfil CDP — ao reutilizar aba aberta, fechar sobressalentes ou filtrar pela aba onde o seletor de total está visível (nunca por valor monetário literal/hardcoded), e registrar `page.url` no erro *fail-closed* para diferenciar aba errada de seletor quebrado; em runners que destroem a sessão no `finally` de finalização, qualquer falha exige reiniciar o ciclo (`prepare` → `fill`).
- Máscara de validade do cartão → parsear `(mês, ano_4_dígitos)` em memória sem logar e formatar conforme o campo da loja (`MM/AA` para inputs únicos mascarados, mês/ano separados para selects); enviar `MM/AAAA` em campo mascarado `MM/AA` trunca ou falha na validação.
- Detecção de cartão salvo vs. novo cartão → para decidir pular o cofre/preenchimento, usar **allowlist estrita** no `id`/seletor (ex.: regex das bandeiras esperadas + identificador numérico) **+ `is_visible()`**, nunca denylist de `_pix`/`_new_credit_card` — denylist rotula boleto, saldo, débito ou `id` vazio como cartão salvo. Quando o bloco do cartão salvo agrupar também as opções de parcelamento (múltiplos rádios no mesmo container), não exigir `checked_radios.count() == 1` no container inteiro — valide container único, visível e com texto não vazio, ou restrinja a contagem apenas ao subgrupo de seleção do cartão. Em testes sintéticos de rádio oculto (`display: none`), marcar com `locator.evaluate("el => { el.checked = true; }")` (`.check(force=True)` falha em elementos sem área renderizada) e cobrir negativos explícitos (boleto, saldo, `id` vazio, oculto). Quando o formulário/iframes do cartão só abrem após clicar no rádio de "novo cartão", acionar esse clique em fallback controlado (ou via flag explícita de override) e aguardar os campos antes de ler/preencher o cofre.
- Checkouts multi-etapa (botão de avanço vs. botão final) → mapear cada tela até a revisão final via inspeção de DOM antes de definir `finalize`, e nunca deixar seletores amplos (`button[type='submit']`, classes genéricas de botão primário) como fallback de finalização — eles casam com botões intermediários ("Continuar"). Separar seletores de avanço (`advance_button` / `advance_steps`) do seletor exato do botão final de compra. Quando o botão final tiver múltiplas instâncias no DOM (ex.: layouts mobile/desktop compartilhando o mesmo `id`), qualificar o seletor com `:visible:not([disabled])` e usar `.first` para evitar erro de *strict mode* e não prender `.first` em uma instância visível+desabilitada (spinner/estado intermediário, que vira timeout de ação); cobrir no teste sintético tanto uma instância oculta quanto uma visível+`disabled` **antes** da válida.
- Confirmação de avanço (*fail-closed*) → antes de clicar no botão de avanço após preencher iframes de pagamento, disparar `blur()` em `document.activeElement`, aguardar validação assíncrona breve e rolar o botão para o viewport (`scroll_into_view_if_needed`); permitir uma segunda tentativa de clique apenas em botões intermediários de avanço (**nunca** no botão final de compra), caso o primeiro clique só retire o foco do iframe/tooltip. Após clicar, não engolir timeout/exceção de transição — silenciar o erro produz falso positivo ainda na mesma tela. Quando uma etapa intermediária exibir dois botões de avanço (ex.: principal + duplicata no rodapé), não aceitar "outro botão de etapa ainda visível" como prova de transição: exigir que o botão clicado suma ou que o botão final apareça; só usar presença de botão de etapa como sinal ao sair do formulário inicial. Após o loop de etapas intermediárias em SPAs, aguardar o botão final com `wait_for(state="visible")` explícito (não confiar só em `domcontentloaded` nem em poucas iterações curtas de `sleep`). Dimensionar o timeout do cliente HTTP para cobrir a soma das esperas de transição (ou cancelar a sessão no timeout, evitando sessão viva até o TTL). Em handlers *zero-knowledge* que suprimem a mensagem bruta da exceção, devolver códigos fixos de etapa (ex.: `etapa=1_card_form_disabled`, `etapa=1_card_form_no_transition`, `etapa=2_installments_no_transition`, `etapa=3_review_not_loaded`) em vez de apenas `type(exc).__name__`, preservando sigilo sem cegar a depuração.
- Valores monetários fragmentados no DOM → normalizar `\xa0` (NBSP) e quebras de linha entre inteiro, separador e centavos (ex.: `"R$\n60\n,\n88"`) antes do parse numérico; em telas de revisão onde o container da etapa anterior some, usar o seletor específico da própria revisão em vez de fallbacks amplos de frações de preço (que capturam frete ou upsell como total). Quando a linha do total exibir preço cheio riscado ("Antes:") junto do valor final e cópias ocultas (desktop/mobile), excluir a classe de preço anterior (ex.: `:not(.andes-money-amount--previous)`) e filtrar `:visible`, confirmando `count == 1` na calibração — ler o nó errado sobre-estima o total ou mascara divergências de frete. Quando o total na revisão vier prefixado pela parcela (ex.: `1x R$ 60,88`), remover **apenas** o prefixo `^\s*1x\s+` antes do parse — nunca remover `2x`/`3x`, pois aceitar uma parcela isolada subestima o total real e fura tetos de gasto. Em testes Playwright sintéticos, HTML colapsa `\n` literal dentro de um único `<div>` para espaço — renderizar cada fragmento em `<span style="display:block">` para reproduzir fielmente `inner_text()`.
- Sonda Python/Playwright remota via SSH → quando o script contiver regex ou aspas simples internas, gravar o arquivo com `ssh host 'cat > /tmp/probe.py' <<'EOF'`, executar com o venv dedicado e remover ao final; embutir o código dentro de `ssh host 'python - <<"PY" ...'` quebra no quoting do shell local.
- Ação "não funcionou" → screenshot + DOM antes de nova tentativa.
