# Auditar gasto real (Hermes + Jev + FreeLLMAPI)

Antes de responder "qual modelo está rodando" ou "por que o gasto está alto",
cruze as **três** fontes reais — nunca conclua só pelo `config.yaml`:

1. **`~/.hermes/logs/jev-decisions.jsonl`** — agregue `kind=route` (campo
   `routed` + `reason`) e `kind=route_effective` (`effective_request_model`).
   Mesmo com `routing: on`, a maior parte dos turnos pode ficar no modelo
   principal por `low confidence`, `large context` (cache ativo acima de
   `sticky_context_tokens`), `hard` ou `you pinned this model`.
2. **`~/.hermes/state.db`** — agrupe `session_model_usage` por `task` e `model`.
   Tarefas auxiliares (`background_review`, `prompt_suggestion`) **não passam
   pelo Jev**: herdam o modelo principal do `config.yaml`.
   - **Chave de config ausente do schema é ignorada em silêncio.** Antes de
     confiar que uma chave `auxiliary.<tarefa>` roteia a tarefa, confirme que ela
     existe no `DEFAULT_CONFIG` **e** que o módulo da tarefa a lê (ex.:
     `agent/prompt_suggestion.py`); chave "fantasma" não dá erro, apenas roda a
     tarefa no modelo principal — que pode ser o caro. Foi o caso de
     `auxiliary.prompt_suggestion` (US$ ~1/dia invisível no `helium`): o toggle
     real de sugestão de prompt é `display.prompt_suggestions`, não a chave
     `auxiliary.*`. Para desligar um auxiliar caro, `hermes config unset` da
     chave fantasma **mais** o toggle de display; para trocar o modelo, o
     caminho é `auxiliary.free_only: true` + `auxiliary.openrouter_model`
     (default free em `agent/auxiliary_client.py`: procura `_OPENROUTER_MODEL`).
3. **FreeLLMAPI (`/app/server/data/freeapi.db` no container)** — confirme
   `requests` por `client_agent`/`status` e `api_keys` (rode
   `PRAGMA table_info(api_keys)` antes do `SELECT`; nomes de coluna variam).
   O `routing.json` do Jev só seleciona modelos OpenRouter e **não** conhece
   `freellmapi:auto`; para usar o proxy gratuito no Hermes, verifique
   `delegation.backends.model_map` (`executor_free` como `default`).

## Antes de agir: já está aplicado? a fatia é grande o bastante?

Duas perguntas baratas poupam o trabalho inteiro. Faça as duas **antes** de
propor mudança de custo ou aceitar "instalar mais um gateway grátis":

- **A mudança já está aplicada?** `session_model_usage` mostra a data da
  última execução **por modelo e por tarefa**. Se uma auxiliar (`background_review`,
  `prompt_suggestion`) deixou de aparecer no modelo caro depois de um timestamp,
  a migração já ocorreu — settings auxiliares carregam no start do gateway, então
  confira também o horário do último restart. Compare **timestamps**, não só
  totais, senão você propõe (e cobra por) trabalho já feito.
- **Meça a fatia que a camada nova absorveria.** Agrupe o custo por `task`+`model`
  e some só os tiers que ela substituiria. Se tiers grátis/baratos são uma fração
  pequena do gasto (ex.: < 5%) e o modelo principal carrega o resto, instalar o
  gateway **não muda a conta** — rejeite com o número medido, não com a
  impressão de que "mais grátis = mais barato".

## Sessão longa é o driver; o lever é o teto de compressão

Quando o modelo principal (o caro) carrega ~95% do gasto, a causa costuma ser
**sessão longa reenviando contexto grande**, não as auxiliares. `compression.threshold:
0.50` **sem `threshold_tokens`** só dispara a compressão em 50% da janela do
modelo — num modelo de contexto grande isso deixa a sessão inchar até milhões de
tokens de input/cache-read (medido: 40–80 msgs, ~23M input + ~100M cache-read em
8 dias; o Jev travou dezenas de decisões por `large context`). Levers, em ordem:

1. **Higiene de sessão (sem config):** `handoff` + `/new` quando o contexto
   crescer, com aviso de 1 linha ao usuário quando o Jev sinalizar `large context`.
2. **`compression.threshold_tokens` (ex.: `200000`)** comprime mais cedo e corta
   o pico. Custo honesto a declarar: descarta contexto antigo da sessão corrente
   e adiciona compressões (baratas). **Requer aprovação** por mudar comportamento
   — ofereça o valor e o tradeoff, não aplique sozinho.

## Vigia diário sem LLM

`~/.hermes/scripts/vigia_gasto_ia.py` (`no_agent=True`, cron `every 240m`,
`--status` para leitura manual) agrega `state.db`, `jev-decisions.jsonl` e
`freeapi.db` e alerta se o gasto do dia atingir **US$ 5,00** ou **+50% acima da
média 7d**. Quando `large_context` aparecer no Jev, avise em 1 linha no fim da
resposta para o usuário mandar `handoff` e `/new`.

Ao mexer nesse script, duas armadilhas de contagem já custaram números errados:

- **Custo de sessão que cruza a meia-noite tem de ser somado por DELTA, não por linha.** `session_model_usage` guarda custo **acumulado** por sessão; somar as linhas todo dia duplica o total de quem atravessa o dia. Grave um snapshot por linha (`row_key = sessão|modelo|tarefa|provider|url|modo` → custo atual) em `~/.hermes/cache/vigia_gasto_ia.state.json` e atribua ao dia só `custo_novo − custo_snapshot`. Teste com uma simulação sintética (sessão de US$ 2,00 às 23:50 → US$ 2,35 às 00:10 deve dar 2,00 no dia 1 e 0,35 no dia 2).
- **DB em container grava `created_at` em UTC — converta a fronteira do dia.** O dia local (`America/Sao_Paulo`, `-03`) tem de virar janela UTC antes de consultar `freeapi.db` (`docker exec … node -e` com `better-sqlite3`), senão o resultado desloca 3 h. E passe os limites como **parâmetros posicionais** (`?`/`get(ini,fim)`), nunca interpolados na string SQL.
