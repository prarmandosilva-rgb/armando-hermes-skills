# Data flywheel e vazamento entre dev e holdout

Base: princípios de *Designing Machine Learning Systems* (Chip Huyen) — o ganho
sustentado de um sistema de ML vem do ciclo dados→modelo→dados, e a validade
desse ciclo morre no momento em que o conjunto de teste contamina o de
desenvolvimento.

## 1. O data flywheel é o motor de melhoria

- **Ciclo**: produção gera dados → dados viram casos de eval → falhas apontam a
  correção → sistema muda → produção gera dados melhores. Cada volta apertada
  rende mais que um prompt reescrito de memória.
- **Por que vence**: o modelo/prompt melhora contra o **tráfego real**, não contra
  a imaginação de quem escreveu os casos. O erro que o usuário encontrou hoje é
  o teste de regressão de amanhã.
- **Flywheel só roda se fechar a volta**: caso de produção que não entra no
  dataset volta a falhar. Registre a ligação `falha → item → critério → score`.
- **Vantagem é cumulativa**: o dataset cresce em cobertura (fatias raras,
  adversariais, borda) sem você inventar caso; o sintético complementa, não
  substitui (§2 de `frameworks-evals.md`).
- **Custo escondido**: volume e privacidade. Amostre, anonimize e rotule só o que
  tem "porquê" — item sem critério é peso morto.

## 2. Capturar falhas reais sem vazar dado

**O que logar por requisição** (mínimo necessário, retenção curta):

- `id` da requisição, timestamp, versão de prompt/modelo/dataset;
- entrada **redigida**, saída do sistema, e o critério/score automático quando
  houver;
- sinal de feedback do usuário (aceite, edição, "não sei", recusa, retentativa);
- metadado de contexto (idioma, categoria de tarefa, slice de negócio) — sem
  identificador pessoal.

**Remover antes de persistir** (não depois):

- PII: nome, e-mail, telefone, CPF/CNPJ, endereço, documento, IP, conta;
- segredos: chave de API, token, senha, cookie, connection string;
- dados de cliente sob contrato/NDA — anonimize ou use só a estrutura do caso;
- substitua por marcadores estáveis (`<PII:email>`, `<SEGREDO>`) para manter a
  forma da falha sem o conteúdo.

**Feedback implícito vs explícito**:

| Tipo | Exemplos | Uso |
|---|---|---|
| implícito | retentativa, edição manual, abandono, copiar sem editar, clique em "regenerar" | sinal de *triagem* barato, N alto; não é rótulo de correção |
| explícito | 👍/👎, comentário, correção informada, escalonamento | sinal de *rótulo*, N baixo; peso maior na curadoria |

- Feedback implícito diz "algo falhou", não "o quê"; cruze com score do eval e
  com análise de erro (§7 de `frameworks-evals.md`) para achar a causa.
- **Sempre anonimizado e ético**: avise no produto o que é coletado, limite o
  propósito a melhoria do serviço, e não transforme log de execução em dado de
  treino sem base para isso.

## 3. Pipeline: falha de produção → caso de eval

```
"falha" de produção (feedback/score baixo)
  -> selecionar amostra (drenar erro raro, não o caminho feliz)
  -> anonimizar/redigir PII e segredo
  -> rotular (humano: input, referência, expected_behavior)
  -> deduplicar contra dev e holdout existentes
  -> virar item do golden dataset
       {id, input, reference, slice, difficulty, expected_behavior,
        origem:"producao-anonimizada", data, criterio}
  -> destino: dev (se o caso causou correção) ou holdout (se é avaliação)
  -> rodar e observar: caso entra no baseline e no gate de regressão
```

- **Rotular com critério nomeado** (`expected_behavior` textual) e referência
  quando houver — sem critério, o item não mede nada.
- **Fatia forte**: todo caso de produção traz `slice` (caminho feliz, borda,
  adversarial, categoria de usuário) para a análise por slice continuar honesta.
- **Regra de ouro**: o exemplo que inspirou o prompt é **`dev`, nunca `holdout`**.
  Caso que motivou a correção nasce marcado `dev`; o `holdout` só recebe casos
  que nunca foram vistos em ajuste.

## 4. Data leakage entre `dev` e `holdout`

**O que é**: o `holdout` contamina o `dev` — um caso do `dev` é igual, quase igual
ou fonte do mesmo evento que um caso do `holdout`. O score fica otimista e o
"ganho" é overfitting, não qualidade.

**Formas típicas**:

- **duplicata exata** (mesmo input, `id` diferente) ou **quase-duplicata**
  (paráfrase, espaços, maiúsculas, mesma pergunta com outro exemplo);
- **vazamento por grupo**: o mesmo usuário/empresa/documento/thread aparece no
  `dev` e no `holdout`, mesmo com inputs diferentes;
- **vazamento temporal**: o `holdout` é uma amostra aleatória do mesmo período;
  o `dev` "já viu" a resposta do futuro;
- **vazamento por cluster/fonte**: o caso `holdout` é variante superficial de um
  `dev` vindo da mesma origem;
- **contaminação de prompt**: o `dev` (ou few-shot) contém texto que está no
  treino do modelo avaliado; ou o caso `holdout` foi usado para escolher o prompt.

**Como prevenir**:

1. **Split por grupo/tempo/cluster, não aleatório** — agrupe por entidade
   (usuário/thread/documento), ou corte por data: `holdout` = período futuro
   nunca visto; dentro de um grupo, todos os casos caem no mesmo lado.
2. **Dedup semântico** — além de hash exato, compare embeddings/normalização
   (lowercase, strip, acento, número mascarado) e remova candidatos do `holdout`
   quando ultrapassam um limiar de similaridade com qualquer `dev`.
3. **Marcar a origem de cada caso** — campo `origem` (`exemplo-prompt`,
   `producao-anonimizada`, `sintetico`, `variante-paráfrase`) e `data`; na
   revisão, falhe se um item marcado `exemplo-prompt` aparecer no `holdout`.
4. **Congelar o `holdout`** — versionado no git/LFS, só lido no relatório final;
   nunca usado para ajustar prompt, escolher few-shot ou calibrar juiz.
5. **Holdout só em relatório** — CI/gate decide por `dev`; `holdout` aparece só
   na entrega (baseline, deltas, piores casos). Se o `holdout` virar alvo de
   ajuste, ele deixou de ser holdout.
6. **Teste de contaminação** — rode uma verificação barata (hash + similaridade +
   checagem de origem) no duto que promove caso para `holdout`: falha explícita
   se o caso já aparece no `dev` ou foi usado em ajuste.

## 5. Checklist

1. Toda falha real relevante vira caso de eval com critério, fatia e origem?
2. O log é mínimo e a PII/segredo é removida *antes* de persistir?
3. Feedback implícito só triagem; feedback explícito é rótulo?
4. Caso de produção que inspirou o prompt está marcado como `dev`?
5. Split é por grupo/tempo/cluster — nunca aleatório?
6. Há dedup semântico entre `dev` e `holdout` antes de promover?
7. `holdout` congelado, versionado e presente só no relatório?
8. Existe teste de contaminação que falha se `exemplo-prompt` ou duplicata
   entrar no `holdout`?
