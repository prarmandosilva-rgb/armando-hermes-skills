# Piloto mobile — roteiro de QA do portal do professor

Fluxo completo (login → SD → agendamento) com evidência visual, executado no venv
`~/.hermes/browser-venv` porque o `browser_exec` não consegue injetar o header de
identidade do Cloudflare Access (sem header o portal responde "Não foi possível
verificar seu acesso").

```python
from playwright.sync_api import sync_playwright
EMAIL = "teste.qa@labmaker.institucional"
OUT = "/home/armando/.hermes/cache/scratch/piloto"; os.makedirs(OUT, exist_ok=True)
errs = []
with sync_playwright() as p:
    b = p.chromium.launch(headless=True, args=["--no-sandbox"])
    ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                        is_mobile=True, has_touch=True,
                        extra_http_headers={"cf-access-authenticated-user-email": EMAIL})
    pg = ctx.new_page()
    pg.on("console", lambda m: errs.append(f"{m.type}: {m.text[:160]}") if m.type == "error" else None)
    pg.on("pageerror", lambda e: errs.append(f"pageerror: {str(e)[:160]}"))
```

O portal é SPA (`/` o tempo todo): navegação por `get_by_role("button", name="Gerar SD" | "Minhas SDs" | "Agendar Aula")`, nunca por URL.

## Passo 1 — Gerar SD

IDs dos campos: `#sd-laboratorio`, `#sd-serie` (label `1ª série do Ensino Médio`),
`#sd-componente` (texto livre), `#sd-turma`, `#sd-qtd-alunos`, `#sd-qtd-equipes`,
`#sd-alunos-por-equipe` (calculado: alunos ÷ equipes), `#sd-n-aulas`, `#sd-tema`.
**Não existe campo de habilidade BNCC** — o backend escolhe no catálogo.

Depois do clique em "Gerar SD":

1. A página mostra `gerando…` + `consultando o catálogo BNCC…`. Espere a
   **ausência** dessa string; parar por `len(body) > N` encerra cedo, porque o
   texto da própria página ("Gerar Sequência Didática") já contém a palavra-chave.
2. Loop de 4 s com teto de ~300 s; gerar leva ~15–40 s e a página cresce de
   ~1,1k para ~2k caracteres.
3. Fechar a aba **não cancela** a geração: a requisição já enviada completa no
   servidor e grava `planos_aula`. Conferir sempre no banco antes de gerar de novo.

## Passo 2 — Minhas SDs e reabertura

Clicar no card pelo texto do título. O que a SD reaberta deve mostrar: título,
laboratório, áreas, ano/série, aulas e os 13 tópicos do NTE, além de
`Imprimir` / `Enviar por e-mail` / `Materiais de Apoio`.

## Passo 3 — Agendar Aula

Campos (sem `id`): `input[type=date]`, botões `Manhã` / `Tarde`, selects na ordem
`[aula de início, quantas HA, SD vinculada, aula da SD]`, `input[placeholder='Ex.: 1ºA']`,
`textarea` de observação, botão `Reservar laboratório`. Sucesso = banner
`Reserva confirmada!` e bloco `Reservas futuras (n)` incrementado.

Data: preencher ISO (`2026-12-01`); o input exibe conforme o locale do browser.

## Passo 4 — Verificações automáticas (rodar em toda tela)

```python
m = pg.evaluate("() => ({sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth})")
# overflow vertical: sw > cw + 1 ⇒ quebra de layout horizontal no mobile
```

Fechar lendo: `errs` (console/pageerror devem estar vazios) e conferindo no banco
que as linhas existem de fato:

```sql
select id, componente, serie, (plano_json->>'n_aulas') as n_aulas,
       length(plano_json::text) as bytes
from planos_aula where professor_email='teste.qa@labmaker.institucional'
order by id desc limit 3;

select a.id, a.turma, a.plano_id, aa.data, aa.turno, aa.aula_posicao
from agendamentos a join agendamento_aulas aa on aa.agendamento_id = a.id
order by a.id desc limit 5;
```

## Classes de defeito que este fluxo já revelou (procurar sempre)

- **Formato de data inconsistente na mesma tela:** `input[type=date]` renderiza
  MM/DD (locale en-US) enquanto a lista de reservas abaixo mostra DD/MM. Checar
  se o documento declara `lang="pt-BR"` e comparar input × render.
- **Campo pré-preenchido com a sugestão da IA:** o bloco "Quantidade de aulas"
  inicia com `duracao_sugerida.aulas` (a sugestão) em vez do `n_aulas` real do
  plano, e o botão "Aplicar sugestão" só aparece quando o campo difere da
  sugestão — como o campo já nasce igual, o botão desaparece e sobra só
  "Salvar", que grava o valor da sugestão sem o `window.confirm` do outro
  caminho. Comparar o `n_aulas` da lista com o valor do input e com o banco. O
  PUT é determinístico (redistribui a Metodologia, sem LLM): JSON maior depois de
  salvar é redistribuição, não regeneração — não acusar de regenerar sem conferir
  o endpoint.
- **Tela reaberta incompleta:** a SD salva reabre só com o resumo (~1,2k chars)
  em vez dos 13 tópicos. Primeiro medir o que o servidor entrega —
  `curl -s -H 'cf-access-authenticated-user-email: teste.qa@labmaker.institucional'
  'http://127.0.0.1:8000/api/sd/<id>?formato=html' | wc -c` e contar `<h2>`. Se o
  HTML vier completo (≈14 kB, ~14 seções), o corte é do componente: o `PreviewSd`
  renderiza num iframe com altura fixa (70vh) e o resto fica no scroll interno,
  invisível no celular. Culpar backend sem essa medição é diagnóstico errado.
- **Título duplicado / link de voltar colapsado:** `← Minhas SDs` espremido em
  coluna estreita ao lado do título indica flex quebrado em 390 px.
- **Geração duplicada:** duas linhas em `planos_aula` do mesmo formulário = falta
  de idempotência (duplo clique e aba fechada geram plano novo).

## Interagir dentro do iframe do documento (trilha, apoio, seções)

O documento é um iframe `srcDoc`; clique em aluno, seleção de aba interna e
destaque **só existem lá dentro**. Use `frame_locator`, nunca o `pg.locator`:

```python
fr = pg.frame_locator("iframe[title^='Trilha —']")
fr.locator("ul.alunos-funcao[data-etapa='0'] .aluno-botao").nth(2).click()
print(fr.locator(".aluno-botao.marcado").count())
```

- **Título do iframe identifica o contexto.** Quando a aba tem um botão por
equipe, o `title` muda com a equipe ("Trilha — Equipe 2"); re-obtenha o
`frame_locator` depois de trocar de aba — o handle antigo aponta para o
`srcDoc` anterior e o clique "não faz nada".
- **Capture o payload do auto-save.** Muito defeito de gravação não aparece na
tela: o estado fica certo no DOM e o `PUT` manda o escopo errado.

```python
enviados = []
pg.on("request", lambda r: enviados.append(r.post_data)
      if r.method == "PUT" and "atribuicoes" in r.url else None)
...
print(enviados[-1])   # tem de trazer SÓ a equipe visível, com TODAS as etapas
```

- **Confirme no banco, não no DOM.** Depois de marcar na equipe 2, a linha da
equipe 1 tem de continuar em `plano_json->'trilha_atribuicoes'`; se sumiu, o
merge do backend não está acontecendo.
- **Documento recortado também é iframe novo:** trocar de página (Equipe 1 → 2)
recria o `srcDoc`; espere o carregamento antes de medir (`wait_for_timeout` de
~2 s) ou o contador vem do documento anterior.

## Validar código novo (frontend é imagem assada)

O portal servido na 3000 é o build dentro da imagem `armando-frontend`. Mudança
em `frontend/src` não aparece até rebuild — rodar o roteiro na 3000 depois de um
fix valida **código velho**. Sequência que funciona, com aprovação explícita
(build não é deploy):

```bash
docker build -t armando-frontend:qa frontend/          # não substitui a imagem em uso
docker run -d --rm --name qa_front -p 127.0.0.1:3100:80 \
  --network $(docker inspect labmaker_frontend --format '{{range $k,$v := .NetworkSettings.Networks}}{{$k}}{{end}}') \
  armando-frontend:qa
```

Rodar o roteiro contra `http://127.0.0.1:3100/` mantendo o mesmo header de
identidade e a mesma API; guardar 3000 como "antes" e 3100 como "depois".
Encerrar com `docker rm -f qa_front` e conferir que a 3000 continua na imagem
antiga (`docker inspect` → mesmo `{{.Image}}`).

## Provar que o fix entrou (métricas antes × depois)

"Parece melhor" não é aceite. Rodar o MESMO script contra 3000 (antes) e 3100
(depois) e comparar números: screenshot é para o usuário, número é para o
parecer.

```python
d["iframe"] = pg.evaluate("""() => { const f = document.querySelector('iframe');
  if (!f) return null; const r = f.getBoundingClientRect();
  return {h: Math.round(r.height),
          scroll: f.contentDocument ? f.contentDocument.documentElement.scrollHeight : null}; }""")
d["h1"] = pg.evaluate("""() => { const f = document.querySelector('iframe');
  try { return f.contentDocument.querySelectorAll('h1').length; } catch (e) { return 'erro'; } }""")
```

- **Truncamento:** `h` muito menor que `scroll` = documento cortado (`591 ×
  15.578`); `h ≈ scroll` (diferença < 50 px) = altura automática funcionando
  (`15.301 × 15.299`).
- **Título único:** contar `<h1>` dentro do `contentDocument`. Se o documento
  servido tem 2 e a tela mostra 1, conferir se o restante é heading legítimo de
  seção antes de acusar duplicidade — ocultar só o primeiro é o comportamento
  esperado do preview.
- **Data:** três casos, lendo a mensagem na tela — `31/02/2026` → erro de formato;
  `01/01/2020` → "essa data já passou"; `12/01/2026` → tem de ser interpretada
  como 12/jan (passada) e não 1/dez. É o terceiro que prova que a ambiguidade
  DD/MM × MM/DD morreu.
- **Não regressão:** `scrollWidth - clientWidth` e a lista de console errors
  iguais a zero nas duas builds; sem isso o "depois" pode estar bonito e quebrado.
- **Comparação like-for-like:** se o deploy levou API **e** frontend, os números
  do "depois" mudam também por contrato novo do backend (ex.: a visão do
  professor deixou de embutir o Relatório de Atividade e o documento encurtou de
  ~15,3k para ~10,9k px de altura). Antes de chamar de regressão, separar o que
  mudou por build de frontend do que mudou por resposta da API — e dizer isso no
  parecer.
- **Fechar o aceite em produção:** depois do `up -d --no-deps`, rodar o MESMO
  script contra a 3000 e guardar os números; o build de QA em 3100 valida o
  código, não a imagem que o professor vai usar.
- **Sem deixar lixo:** subir o container de QA sem `--rm`, medir e só então
  `docker rm`; guardar a imagem (`armando-frontend:qa-<data>`) para o deploy
  aprovado e reconferir que a 3000 segue no mesmo `{{.Image}}`.

## Efeito colateral esperado

O roteiro **grava** em `planos_aula` e `agendamentos` do usuário de teste. Ao
terminar, listar os IDs criados na resposta e oferecer limpeza explícita — nunca
apagar por conta própria.
