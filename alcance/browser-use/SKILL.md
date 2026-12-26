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
- Preferir API/extração simples quando a página é estática.

## Depuração

- Página em branco → erro de console e status HTTP.
- Elemento não encontrado → listar candidatos por texto antes de chutar seletor.
- Formulário com múltiplos iframes cross-origin (ex.: SDKs de pagamento) → inspecionar `frames` e estrutura (host, `id`, `placeholder`, contagem — nunca `input.value`) e mapear o seletor de iframe **por campo** com fallback para a página principal; assumir um único container iframe deixa de fora campos divididos em frames separados ou mantidos no DOM principal (ex.: titular, documento).
- Checkout *fail-closed* (total ilegível / HTTP 422) → confirmar que a sessão foi aberta na URL de pagamento/resumo onde o total e os campos do cartão estão renderizados (nunca na página inicial da loja); em runners que destroem a sessão no `finally` de finalização, qualquer falha exige reiniciar o ciclo (`prepare` → `fill`).
- Máscara de validade do cartão → parsear `(mês, ano_4_dígitos)` em memória sem logar e formatar conforme o campo da loja (`MM/AA` para inputs únicos mascarados, mês/ano separados para selects); enviar `MM/AAAA` em campo mascarado `MM/AA` trunca ou falha na validação.
- Ação "não funcionou" → screenshot + DOM antes de nova tentativa.
