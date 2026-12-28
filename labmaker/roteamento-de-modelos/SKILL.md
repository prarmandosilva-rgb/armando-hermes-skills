---
name: roteamento-de-modelos
description: "Use when choosing or configuring which model answers what."
version: 1.0.0
author: Hermes Agent
license: MIT
tags: [modelo, custo, openrouter, jev, roteamento, plan-act]
metadata:
  hermes:
    tags: [modelo, custo, openrouter, jev, roteamento, plan-act]
    related_skills: [labmaker-ops, labmaker-sd, vault-labmaker, arquitetura-padrao-vps]
---

# Roteamento de modelos — quem responde o quê, e por quanto

> Para novas automações, crons ou scripts na VPS, siga o fluxo obrigatório em
> `arquitetura-padrao-vps` (`Jev` → `executor_free` em `127.0.0.1:3001` → OpenRouter;
> detalhes do proxy em `references/freellmapi.md`).

## When to Use

- Vou escolher ou trocar o modelo de uma tarefa do LabMaker (SD, trilha, DEP).
- Vou instalar, configurar ou diagnosticar o Jev (TypeSafe) como roteador.
- Alguém pergunta se um modelo "mais rápido" sai mais barato.

## A regra que manda em todas: escada por preço real, medida

**Nunca montar tiers por impressão de velocidade.** Medir preço de entrada e
saída por 1M tokens no catálogo do OpenRouter antes de decidir a ordem. O tier
barato TEM de ser o mais barato de verdade, senão rotear para baixo custa mais
caro que ficar em cima — e o roteador inteiro vira desperdício pago.

Snapshot medido (preço in/out por 1M, muda com o tempo — remedir antes de usar):

| modelo | in | out |
|---|---|---|
| `mistralai/mistral-5-nano` | 0,042 | 0,12 |
| `z-ai/glm-5.3` | 0,07 | 1,40 |
| `deepseek/deepseek-v4.1-flash` | 0,13 | 0,59 |
| `google/gemini-3.5-flash-lite` | 0,30 | 2,50 |
| `google/gemini-helium` | 1,50 | 7,50 |
| `anthropic/claude-opus-5.5` | 4,00 | 20,00 |

"Flash-lite" não é sinônimo de barato: o nome sugere leveza, o preço diz outra
coisa. Escada sã: barato → médio → caro, cada degrau ~5× o anterior.

## Plan/Act no LabMaker (modelo por tarefa, não um para tudo)

| tarefa | variável | modelo | por quê |
|---|---|---|---|
| SD (raciocínio pedagógico) | `SD_MODEL` | `gemini-helium` | precisa de raciocínio; ~US$ 0,12 e 2–4 min por SD |
| contrato do desenhista (peças + 3D) | `PRANCHA_MODEL` | `gemini-helium` | exige noção espacial 3D (flash-lite erra eixo vertical); ~US$ 0,02/prancha, `max_tokens >= 4000` e `reasoning=low` |
| trilha anual | `TRILHA_MODEL` | `gemini-3.5-flash-lite` | tarefa de forma, texto curto |
| DEP | `DEP_MODEL` | `gemini-3.5-flash-lite` | idem |
| fallback do DEP | `DEP_MODEL_FALLBACK` | `deepseek-v4.1-flash` | rede de segurança |

- **`OPENROUTER_MODEL` é default de quem não tem variável própria** — deixar o
  modelo caro ali faz tarefa barata pagar caro sem ninguém ver. Toda tarefa com
  variável própria precisa de valor setado no `.env` **e** a chamada precisa
  passar `modelo=` explicitamente: chamada que omite o argumento herda o global
  mesmo com a variável criada. Caso real: a definição da prancha chamava
  `gerar_json(contexto, sistema=…)` sem `modelo=` e rodava no hydrogen por
  herança, meses de custo invisível; o conserto é `modelo=os.getenv("PRANCHA_MODEL") or None`
  na própria chamada. Ao criar variável nova, procure o chamador e confirme que
  ele a lê — variável no `.env` sem leitor é decoração.
- **Modelo de raciocínio precisa de teto de tokens alto** (`SD_MAX_TOKENS`): com
  teto curto ele gasta tudo pensando, devolve `content` nulo e o erro aparece
  como `'NoneType' object has no attribute 'strip'`. Todo wrapper de JSON tem de
  passar `max_tokens` e nomear `finish_reason`/`reasoning_tokens` quando falha.
- **Subir o teto pode não bastar — para tarefa de esquema, reduza o raciocínio.**
  Um modelo de raciocínio consome o teto inteiro e devolve `content` vazio com
  `finish_reason=length` e `reasoning_tokens == max_tokens` (visto com 36k).
  Quando a saída é JSON de forma fixa, `reasoning: {"effort": "low"}` no corpo
  da requisição derruba o gasto de raciocínio (medido: 136 → 16 tokens num
  prompt trivial) e responde mais rápido que qualquer teto. Exponha por
  variável de ambiente (ex.: `LLM_REASONING=low`) e aplique no corpo, não caso a
  caso.
- **`reasoning: {"enabled": false}` responde 400 no OpenRouter** — o mesmo vale
  para `max_tokens: 0`. Não existe "desligar": o menor esforço é `effort: low`.
  Provar o parâmetro com uma chamada trivial antes de confiar nele, porque um
  400 silencioso num caminho com retry parece "modelo que pensa demais".
- **A variável só vale no wrapper que o caminho real usa.** Este projeto tem
  dois: `llm.gerar()` (texto) e `llm.gerar_json()` (JSON mode). A geração de SD
  passa por `gerar()`; instrumentar só o `gerar_json()` deixa a variável
  configurada, o log limpo e o comportamento idêntico — o raciocínio continua
  consumindo o teto inteiro. Antes de culpar o modelo, siga o import do módulo
  que gera (`grep -n "from llm import" app/*.py`) e confirme que o payload sai
  com o campo; um `print` do payload numa chamada real custa menos que uma
  bateria paga.
- **Conferir depois de subir:** a versão do prompt e as variáveis de ambiente
  do processo dentro do container, não só o `readiness`.
- **Trocar modelo é mudança de ambiente, não de arquivo.** O processo lê as
  variáveis no start: salvar o `.env` não muda nada em produção. `docker compose
  up -d` recria com o ambiente novo; `--build` só é necessário quando o código
  mudou. Provar dentro do container (`printenv SD_MODEL`), nunca pelo `readiness`.
- **Rodada de acerto com modelo caro, bateria com modelo barato.** Para acertar
o desenho/contrato vale pagar o frontier (`anthropic/claude-opus-5.5`, 4/20 por
1M); depois da aprovação, os testes rodam no modelo barato. Custo por SD medido
numa bateria de três áreas: **~US$ 0,78** com `SD_MAX_TOKENS=36000` e uma
tentativa truncada — não os ~US$ 0,35 que a tabela de preços sugere. Orçamento a
partir de estimativa subestima pela metade; em 100 SDs/mês são ~US$ 78 contra
~US$ 12 do hydrogen. Bateria não interativa pode usar o sufixo `:batch` do mesmo modelo, a
metade do preço.
- **Checar saldo antes de rodada paga:** `GET /api/v1/credits` devolve
`total_credits` e `total_usage`; o saldo é a diferença. Dizer ao usuário quantas
SDs ainda cabem em vez de descobrir no meio.
- **Modelo mais caro não é modelo mais obediente de graça:** subir de hydrogen
para Opus aumentou a qualidade do contrato e trouxe tentativa truncada — com o
teto de tokens antigo o primeiro JSON veio cortado e só o retry passou. Subir
`SD_MAX_TOKENS` junto com o modelo, senão a conta paga duas gerações.
- **O candidato natural para a bateria é o modelo barato de raciocínio com o
  raciocínio desligado**, não o frontier: `z-ai/glm-5.3` sai a ~US$ 0,016 por SD
  (48× menos que o Opus) e serve para rodar volume. Testar antes de descartar —
  ele reprova de um jeito fácil de confundir com "modelo ruim": `content` vazio
  com `reasoning_tokens == max_tokens`.
- **Medido e reprovado para produção: `z-ai/glm-5.3`.** Dez componentes, prompt
  v19, mesmo revisor — 6/10 aprovadas limpas, **8 de 8 precisaram de retry**, 2
  devolveram JSON inválido mesmo na segunda chance, 2 saíram com peça
  atravessada, 2 repetiram erro de percurso. Barato não compensa quando 4 de 10
  chegariam ao professor com defeito que ele não audita. Veredito: serve para
  bateria de triagem (US$ 0,032/SD), não para a geração de produção.
- **Taxa de retry é o indicador que o custo esconde.** O custo por SD já inclui
  as duas chamadas, então um modelo que acerta só na segunda parece barato —
  leia `chamadas > 1` como "não obedece na primeira" e trate como sinal de
  qualidade, não como detalhe de telemetria.
- **Bateria de capacidade: N temas x N componentes, mesmo prompt, mesmo gate.**
  Rodar `_gerar_plano_core_interno` com o save stubado (`m._salvar_plano = lambda
  *a, **k: 0`), montar a cena e rodar o revisor determinístico dentro do mesmo
  laço, gravando por SD: segundos, chamadas, tokens in/out/raciocínio, custo,
  aviso, partes, peças e defeitos. Aprovação limpa = contrato válido **e** zero
  defeito de desenho **e** sem aviso bloqueante — contar só "gerou plano"
  aprova modelo que entrega desenho impróprio. Rode em background: 10 SDs custam
  ~25 min e o container segue mesmo se o cliente cair.

## Jev (TypeSafe) — instalar, configurar, diagnosticar

**O Jev é camada de decisão, não de julgamento.** Ele recebe um estado e
perguntas tipadas (escolha, nota, sim/não) e responde barato e rápido — não
**vê imagem** e não escreve texto. Então: use para *o que fazer* com um defeito
(vale outra volta? qual tier repara?), nunca para *se existe* defeito. Quem
olha desenho é modelo de visão; quem decide entrega é a conta determinística.

Repositório oficial: `kerpopule/hermes-jev-skills` (o link que circula como
`https://github.com` está truncado). Python puro, sem dependências; instala o CLI
`~/.local/bin/jev`, 13 skills e os plugins `hermes-jev` + `hermes-handoff`.

Rode sempre `python3 install.py --check` antes do `python3 install.py`: o
`--check` mostra exatamente o que seria tocado, sem alterar nada.

### Credencial: o CLI não lê o `.env` do Hermes

Resolução do `jev`: ambiente → keychain (`secret-tool`) → arquivo de credencial
do provider em `~/.config/jev/` (modo 0600). Para reaproveitar a chave do
OpenRouter que a máquina já usa, o caminho é o arquivo de credencial do provider
`openrouter`, gravado com modo 0600 — **nunca** digitando ou exibindo a chave, e
nunca copiando a chave do OpenRouter para o nome da TypeSafe (são contas
diferentes e a autenticação falha).

- Não existe `JEV_BASE_URL=https://openrouter.ai`: a rota do OpenRouter é
  `https://openrouter.ai/api/alpha/decisions`, modelo `~typesafe/jev-latest`, e o
  próprio código escolhe o provider quando encontra a chave do OpenRouter.
- `JEV_PROVIDER` fixa qual provider usar quando a máquina tem mais de uma chave.

### `routing.json` — esquema real

`~/.hermes/jev/routing.json` é **tiers × especialidade**:

```json
{"tiers": {
  "simple": {"general": ["openrouter:deepseek/deepseek-v4.1-flash"]},
  "medium": {"general": ["openrouter:google/gemini-3.5-flash-lite"]},
  "hard":   {"general": ["openrouter:google/gemini-helium"]}
}}
```

Especialidades: `general`, `coding`, `writing`, `research`, `vision`. Pool com
lista leva o modelo mais barato dela. Especialidade não declarada cai no
`general` do tier — e aí a pergunta "que tipo de trabalho é este?" é paga e
descartada.

- **Não existe `safety_rails` nem `min_tier_on_risk` no arquivo.** Palavra de
  risco (production, delete, drop, migration, security, deploy, rm -rf) é
  detectada no código e eleva a tarefa para `medium` **no mínimo**; não há como
  fixar "sempre frontier" por configuração.
- Nomes de tier são `simple`/`medium`/`hard` — `fast`/`standard`/`frontier` é
  vocabulário de outro produto e não é lido.

Template pronto: `templates/routing.json`. Para proxy local de modelos gratuitos (FreeLLMAPI) com OpenCode/Hermes sem tocar no OpenRouter, ver `references/freellmapi.md`.

### `effort` — reasoning.effort dinâmico (ligado em 19/12/2026)

O Jev também escolhe o `reasoning.effort` da chamada, **reusando a nota de
dificuldade que o roteamento já pagou** (não é 2ª chamada). Bloco no `routing.json`:

```json
"effort": {
  "enabled": true,
  "levels": {"trivial": "low", "routine": "medium", "substantial": "high", "expert": "xhigh"},
  "models": {"openrouter:google/gemini-helium": ["low", "medium", "high", "xhigh"]}
}
```

- `levels` mapeia os 4 buckets de dificuldade (`trivial`/`routine`/`substantial`/`expert`)
  para um nível de raciocínio. Aceita dict (por bucket) ou lista de 4 posições.
- **Níveis válidos = `none`/`low`/`medium`/`high`/`xhigh`/`max`.** ⚠️ `minimal`
  **não existe** no core: se aparecer em `levels`, a tabela inteira é rejeitada e
  o effort não liga (falha aberta). O bucket `trivial` deve usar `low`, não `minimal`.
- `models` declara a capacidade por `provider:slug` (a chave do Hermes). Só a
  **modelo efetiva** daquela chamada recebe effort — se o roteamento baixou o modelo
  para outro não listado, nenhum effort é injetado (ex.: turns `simple`/`medium` no
  deepseek/flash-lite não recebem effort).
- Buckets do tier `hard` herdam piso `high` (`TIER_FLOORS`): hard **nunca** recebe
  effort abaixo de `high`. Como o helium só serve o tier hard, na prática ele roda
  em `high`/`xhigh`.
- ⚠️ **Modelos de raciocínio obrigatório rejeitam `none`:** tanto `google/gemini-helium` quanto `mistralai/mistral-5-nano` devolvem **HTTP 400** (`"Reasoning is mandatory for this endpoint and cannot be disabled"`) para `effort: "none"`. Sempre teste `none`/`low`/`medium`/`high`/`xhigh` via chamada trivial ao OpenRouter antes de declarar um modelo em `effort.models`; `mistral-5-nano` e `helium` aceitam `low`/`medium`/`high`/`xhigh`.
- **Declare modelos de raciocínio usados em `simple` em `effort.models`:** sem a entrada, o plugin não injeta clamp e o modelo usa o default do endpoint, podendo gastar milhares de tokens de raciocínio em tarefas triviais. Com `trivial: "low"`, o clamp evita desperdício sem disparar 400.
- Wire: o plugin grava `reasoning_effort` no topo do payload da chamada chat — que o
  OpenRouter honra. Effort explícito do usuário **nunca** é sobrescrito.
- Effort só se aplica com o plugin em `mode=on`; em `shadow` é só observação.

### `jev doctor` — como ler a saída

- `key.present` / `provider` / `source`: se `provider` não for o esperado, o
  keystore achou outra chave na máquina; `JEV_PROVIDER` fixa qual usar.
- `jev.reachable` + `latency_ms`: ~350–400 ms é normal no OpenRouter.
- `tiers_configured`: vazio significa `routing.json` não lido ou fora do lugar.
- `dead_specialty_cells` e `warnings`: apontam pool que não muda o modelo e,
  principalmente, **tier barato mais caro que o de cima** — corrigir a escada
  antes de ligar. A parte de "pool que não muda o modelo" é informativa: a
  pergunta de especialidade viaja na **mesma** requisição da dificuldade, então
  não é chamada extra. Com três modelos para cinco especialidades, a maioria dos
  pools só repete o `general` — aceitar é melhor que inventar modelo não testado
  só para calar o aviso.

### Validar antes de ligar, e ligar em shadow

Dois testes cobrem a escada inteira:

```bash
jev route --prompt "renomeie a variável x para total" --current "deepseek/deepseek-v4.1-flash"
jev route --prompt "rodar deploy em production e drop na tabela antiga" --current "deepseek/deepseek-v4.1-flash"
```

O primeiro tem de cair em `simple` e o segundo em `hard` (palavra de risco +
dificuldade). Depois disso: `/jev routing shadow` — decide e registra sem trocar
modelo. Ligar só quando o log do dia fizer sentido.

### Plugin ligado ≠ plugin trabalhando: três portas, todas fechadas por padrão

1. **As settings do plugin começam vazias** (`routing: not set`, que é `off`).
   Habilitar o plugin no `config.yaml` não liga nada; é preciso
   `hermes config set plugins.entries.hermes-jev.settings.routing shadow` e
   `…settings.notice on`. Conferir com `hermes plugins config hermes-jev`.
2. **Toda capacidade de host vem negada** e o log registra uma linha por checagem
   (`plugin=hermes-jev capability=… decision=deny`). `tools.override` negada é o
   estado correto (o plugin adiciona ferramentas, não substitui as nativas).
   `llm.model_override` negada é o que impede o modo `on` de trocar o modelo —
   conceder é decisão de gasto do usuário:
   `hermes config set plugins.entries.hermes-jev.llm.allow_model_override true`.
3. **O restart do gateway não é seu.** Um gateway em execução não consegue se
   reiniciar (`systemctl --user`, `systemd-run` com atraso — tudo bloqueado,
   porque o restart mataria o processo que chamou). Configurar tudo, verificar o
   que dá por CLI, e pedir ao usuário que mande `/restart` no chat: ele drena as
execuções ativas e a sessão continua. Sem esse restart o hook `pre_llm_call`
   não existe no processo e nenhum turno é roteado.

### Provar que decidiu (o ledger não é o log de decisões)

O plugin e o CLI escrevem em arquivos diferentes, e ler o errado faz um
roteador funcionando parecer morto:

| artefato | quem escreve | conteúdo |
|---|---|---|
| `~/.hermes/logs/jev-decisions.jsonl` | plugin, por turno | `mode`, `tier`, `specialty`, `model`, `confidence`, `difficulty`, `latency_ms`, `applied` |
| `~/.hermes/logs/jev-ledger.jsonl` | plugin, por chamada faturável | contagem e custo — o que `jev ledger` lê |

Em shadow, `applied` é `false` e **isso é o sucesso**: decisão registrada, modelo
intacto. Prova mínima aceitável: um evento em `jev-decisions.jsonl` com
`mode: shadow` depois do turno de teste. Antes de declarar "não funciona",
confira qual arquivo o componente realmente escreve — `jev ledger --total`
zerado não significa nada se o plugin nunca escreveu lá.

### Auditar gasto real (Hermes + Jev + FreeLLMAPI)

Nunca conclua pelo `config.yaml`: cruze as três fontes reais (`jev-decisions.jsonl`,
`state.db`, `freeapi.db`), meça **timestamps** por tarefa antes de propor mudança
(ela pode já estar aplicada) e a **fatia** que qualquer camada nova absorveria
antes de instalar mais um gateway grátis. O driver do gasto costuma ser sessão
longa no modelo caro, e o lever é o teto de compressão. Receita completa, vigia
diário e armadilhas de contagem em `references/auditoria-de-gasto.md`.


## Pitfalls

- **Skill de upstream não se edita para caber no projeto.** As skills que o Jev
  instala (`jev-setup`, `jev-model-routing`, …) são do pacote; a realidade local
  (só OpenRouter, sem conta TypeSafe) mora aqui.
- **CLI funcionando não prova plugin carregado.** São processos diferentes: o
  `jev` roda no shell, o plugin no gateway. Depois de instalar, a única prova de
  que o turno é roteado é um evento novo em `jev-decisions.jsonl` subsequente a
  uma mensagem real do usuário — não `jev doctor`, que só fala do CLI.
- **Diagnóstico que só olha `readiness` mente.** Modelo e prompt mudam no arquivo
  e não no processo: conferir dentro do container.
- **"A geração falhou" na tela pode ser a SD já salva.** Geração de SD leva 2–4
  min; clique repetido bate na guarda de idempotência e volta **409** ("geração
  em andamento"), que o frontend sem tratamento de 409 pinta como erro genérico.
  Antes de acusar modelo ou prompt: log do container (`Plano:` e o status HTTP) e
  uma consulta ao banco na tabela de planos. Medido: a SD estava gravada e a
  tela dizia "não foi possível gerar". A correção de fundo é fila assíncrona —
  requisição acima de ~100 s é cortada pelo túnel, não pelo backend.
- **Tier "rápido" caro é pior que não rotear**: paga a pergunta de dificuldade e
  ainda escolhe o modelo errado por preço. "Modelo por tarefa" pode ser confundido com a equipe que constrói o código (agente + subagentes) versus os motores configurados no `.env` que atendem o usuário final em produção. Deixar explícito qual dos dois está sendo escolhido e qual o custo em produção por ação.
- **Contratos JSON curtos com teto baixo quebram modelos de raciocínio.** Um limite como `max_tokens=1800` é consumido inteiro pelo raciocínio (`reasoning_tokens == max_tokens`, `content` vazio) em modelos como `gemini-helium` e `deepseek-v4-pro`. Contratos de peças/esquema precisam de `max_tokens >= 4000` com `LLM_REASONING=low` antes de trocar `PRANCHA_MODEL` para um modelo com raciocínio.
- **`deepseek/deepseek-v4-pro` reprovado para contrato de desenho:** mesmo com `LLM_REASONING=low` e `max_tokens=4000`, estourou o teto pensando e devolveu vazio em 2/3 casos (19–63 s, até US$ 0,032/chamada). Para desenho estrutural, `gemini-3.5-flash-lite` (~3 s, < US$ 0,001) entrega 3/3 mas erra orientação 3D vertical, enquanto `gemini-helium` (~10 s, ~US$ 0,019) acerta a física com teto 4000.
- **Não prometer economia sem número.** Dizer o custo medido por tarefa
  (milésimos para trilha/DEP, ~US$ 0,12 para SD) em vez de "mais barato".
- **Sem `usage` capturado, custo é palpite.** O wrapper deve guardar o último
  `usage` da resposta (tokens de entrada, de saída e
  `completion_tokens_details.reasoning_tokens`) num global do módulo; a bateria
  soma isso e converte com o preço do catálogo. Nesta base a estimativa pela
  tabela de preços errou por ~2× — só o medido vale para decidir adoção.
