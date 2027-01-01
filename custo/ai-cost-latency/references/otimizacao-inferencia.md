# Otimização de inferência — custo, latência e qualidade

Base: AI Engineering (Chip Huyen) — a unidade de conta não é "uma chamada", é
`tokens de entrada × preço + tokens de saída × preço + tempo do usuário`.
Otimizar é escolher o ponto na fronteira custo × latência × qualidade.

## 1. Métricas de latência e vazão

| Métrica | Definição | Quem sente |
|---|---|---|
| TTFT (time to first token) | requisição → primeiro token (prefill + fila) | quem espera a resposta começar |
| TPOT (time per output token) | intervalo entre tokens na decodificação | quem lê streaming |
| E2E | requisição → último token | usuário de chamada síncrona |
| Throughput | tokens/s ou req/s agregado | custo por token e custo de infra |
| Latência de fila | espera antes do prefill | picos de concorrência |

- `E2E ≈ fila + TTFT + (n_output − 1) × TPOT`.
- **Prefill é compute-bound e paralelo; decode é memory-bound e serial.** Por
  isso prompt longo encarece TTFT e saída longa encarece E2E.
- Meça em **percentis** (p50/p95/p99), não só média; e separe por rota.
- Custo por requisição = `tokens_in × preço_in + tokens_out × preço_out`; saída
  custa tipicamente 3–5× a entrada — cortar output é a alavanca mais forte.
- Registre por requisição: modelo, tokens, TTFT, TPOT, E2E, cache hit, fallback.

## 2. Prompt caching / KV cache e prefix reuse

- **Como funciona**: o provedor guarda o KV do prefixo idêntico e pula o prefill
  na próxima chamada. O desconto costuma ser grande na entrada e o ganho está no
  TTFT (o prefill é a maior parte).
- **Regra de ouro**: prefixo **idêntico, estável e no início**. Ordem:
  `[instrução fixa][ferramentas/schema fixo][contexto estável][parte variável]`.
  Qualquer byte diferente antes do ponto cacheado invalida dali para frente.
- **O que quebra o cache**: timestamp, UUID, nome do usuário, ordenação de
  dicionário/lista instável, `json.dumps` com chaves em ordem variável, trecho
  de histórico que muda a cada turno antes do conteúdo estável.
- **Em multi-turno**: manter prefixo crescente (cache append) e só acrescentar ao
  final; histórico rolante invalida o prefixo.
- **Cache de resposta** (fora do provedor): hash normalizado da entrada (trim,
  minúsculas, remover ruído) → resposta. Útil em pergunta repetida, FAQ, eval.
  Precisa de TTL e invalidação quando muda prompt/modelo/base — inclua a versão
  do prompt no hash.
- Cache não é grátis: escrever/armazenar pode ter custo e expiração. Meça hit
  rate.

## 3. Routing e cascade de modelos

**Routing**: escolher o modelo por requisição antes de chamar.

- **Sinais**: tipo de tarefa (classificação/extrato vs raciocínio), tamanho e
  complexidade do input, exigência de formato, domínio sensível, SLA de latência,
  custo alvo.
- **Como decidir**: regra determinística (rota por tipo de tarefa) é o padrão
  mais confiável; classificador/embedding de complexidade só com eval que mostre
  ganho líquido.
- **Cascade**: barato primeiro, avalia a saída (validade de schema, confiança,
  auto-checagem, regra de negócio), escala para o grande só quando falha.
  - Cuidado com o custo do "sempre escala": paga-se os dois.
  - Latência soma no pior caso — preservar SLA exige timeout curto no degrau
    barato.
  - Qualidade: medir por fatia quantas vezes escalou e se o barato acertou
    quando não escalou (falso "ok" é o erro caro).
- **Fallback por disponibilidade** é diferente de cascade por qualidade: mesma
  ordem, gatilho é erro/timeout/429, não nota.
- **Roteamento por modelo pequeno especializado** (destilado/fine-tuned numa
  tarefa) costuma bater modelo geral pequeno e, às vezes, grande no caso estreito.
- Na VPS, a **escolha de modelo por tarefa e o `freellmapi`** são da skill
  `roteamento-de-modelos`; aqui é o critério de engenharia.

## 4. Batching

- **Offline/batch API**: milhares de requisições em lote com desconto de preço e
  vazão maior; aceita minutos/horas. Ideal para eval, classificação em massa,
  enriquecimento de corpus.
- **Continuous batching** (servidor de inferência): intercala requisições na GPU
  para aumentar vazão sem esperar o lote fechar; reduz custo por token.
- **Não use fila de batch no caminho interativo**: segura a resposta até o lote
  fechar → destrói TTFT.
- **Batch interno** (agrupar N documentos num único prompt): economiza overhead e
  tokens de instrução repetidos, mas reduz precisão por item e complica o
  controle de erro parcial. Meça em eval e limite N.
- **Paralelismo** (concorrência, não batch): chamadas independentes em paralelo
  cortam E2E. Respeite rate limit; use semáforo.

## 5. Streaming

- Reduz **latência percebida** (TTFT vira a experiência), **não** custo nem E2E.
- Exige saída incremental válida: TSX/texto puro sim; **JSON estruturado**
  precisa de parser incremental ou de um último bloco validado — não entregue
  JSON parcial como se fosse final.
- Combina com tool call apenas se o provedor suportar; caso contrário, streame
  só a resposta final.
- Não resolva problema de custo com streaming; use corte de output.

## 6. Quantização e destilação

- **Quantização** (pesos em 8/4 bits, ex.: INT8/INT4): menos memória, mais
  vazão, menor custo de infra próprio; pode degradar raciocínio/instrução longa.
  Aplicável a modelo self-hosted; em API, é decisão do provedor (modelos
  "mini/lite" são a versão prática disso).
- **Destilação**: professor grande gera dados → aluno menor aprende a tarefa
  estreita. Ótimo quando a tarefa é estável e repetitiva; cuidado com dados
  sintéticos ruins (erro do professor vira viés do aluno) e com drift quando o
  negócio muda.
- **Fine-tuning leve (LoRA/PEFT)**: ensina formato/estilo/domínio a modelo
  pequeno, substituindo prompt longo por comportamento aprendido — reduz tokens
  de instrução por chamada.
- **Regra**: primeiro esgote prompt + cache + contexto + saída; depois cascata;
  só então modelo customizado. Sempre com eval no domínio antes/depois.

## 7. Poda de contexto e de output tokens

**Contexto (entrada):**

- Deduplicar chunks e resultados de ferramenta.
- Orçamento por seção (sistema ≤ X, contexto ≤ Y, histórico ≤ Z, saída ≥ W).
- Resumir histórico antigo em vez de reenviar; janela deslizante.
- Extrair só o trecho relevante do documento (compressão) — ver `ai-rag-context`.
- Não mandar o documento inteiro quando um trecho responde.
- Ferramentas: descrever só as que existem na rota; schema enxuto.

**Saída:**

- Instrução explícita de concisão e formato (tabela/lista curta em vez de prosa).
- `max_tokens` calibrado pelo percentil real de saída (ex.: p99 do eval), não por
  chute.
- Pedir só o campo necessário; evitar "explique passo a passo" quando não precisa
  de raciocínio visível.
- Cortar listas (top-N) e limitar citações/repetição.
- Raciocínio em modelo de raciocínio (reasoning tokens) é cobrado como saída:
  reservar o modelo de raciocínio para a fase que exige (plan) e usar modelo
  rápido na execução.

## 8. Tradeoff custo × latência × qualidade

Matriz de decisão (ordem de preferência para a maioria dos sistemas):

1. **Cache de prefixo + contexto enxuto + output podado** — ganho quase de
   graça, risco de qualidade baixo.
2. **Modelo menor via eval** — maior ganho de custo/latência; risco médio,
   controlado por eval e fatia.
3. **Cascata com validação** — bom para volume heterogêneo; custo de engenharia
   e de latência no pior caso.
4. **Batching/streaming** — ajuste de vazão e de percepção; não muda qualidade.
5. **Quantização/destilação/fine-tune** — maior esforço; ganho quando a tarefa é
   estável e o volume justifica.

- **Nunca** otimizar custo sem o eval da tarefa: registre `score` e `custo/latência`
  na mesma tabela e decida com os dois.
- **Orçamento como guardrail**: teto por requisição e por janela (ver
  `ai-guardrails`), com degradação explícita ao estourar.
- **Degradação graciosa**: se o provedor caro cai, servir a versão barata (ou
  cache) e sinalizar — melhor que erro ou fila infinita.
- **Medir de novo depois de mudar**: prompt, modelo e rota mudam juntos com
  frequência; sem re-benchmark, o ganho de ontem é o custo de hoje.
