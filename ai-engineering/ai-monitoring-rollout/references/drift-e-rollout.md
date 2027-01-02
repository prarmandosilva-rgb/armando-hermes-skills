# Drift e rollout de modelos em produção

Base: *Designing Machine Learning Systems* (Chip Huyen) — o modelo aprende uma
relação do mundo, o mundo muda, e a defesa é medir em produção e trocar em pequeno.

## 1. Por que sistemas de ML degradam

Duas causas, com defesas distintas:

- **Mudança do mundo (drift)** — a relação entrada→saída mudou; nada no código
  mudou, então teste de unidade não pega.
- **Mudança do software** — bug de feature, ingestão quebrada, versão de
  biblioteca, ordem de campo, timeout: pega com teste e log, não com estatística.

Degradação costuma ser **gradual** (0,5 p.p./semana), não um penhasco; alarme
precisa de tendência (janela, delta), não só limiar absoluto. Monitoring existe
para decidir quando **retreinar/reajustar**.

## 2. Data drift / covariate shift

P(X) muda, P(Y|X) fica igual: o input mudou de distribuição, a regra não.

| Método | Uso | Observação |
|---|---|---|
| estatística descritiva por janela | média, desvio, nulo, cardinalidade, comprimento | barato, primeiro a rodar; pega quebra de ingestão |
| K-S | feature contínua, amostra vs baseline | dá estatística e p-valor; com N grande, p baixo sem efeito real |
| qui-quadrado | feature categórica | exige contagem por categoria |
| PSI | binado, padrão de indústria | <0,1 estável; 0,1–0,2 atenção; >0,2 alarme |
| distância/centroide de embedding | texto, tópico, intenção | detecta tema novo sem rotular; amostre antes |
| novidade de vocabulário | tokens, entidades | termos fora do baseline |

**Limiares**: significância + tamanho de efeito (p-valor sozinho dispara com
volume grande; PSI ignora amostra pequena). Mesma janela e público (semana de
promoção é drift de calendário). Baseline congelado com versão/período/hash.
Monitore **drift de feature** e **drift de predição** (classes, recusa, scores):
predição divergindo sem input divergir é concept drift.

**O que fazer**: confirmar que não é bug de ingestão/schema/unidade; segmentar
(fatia, cliente, canal, região); ver se o negócio caiu junto; agir proporcional
(aviso → revisar prompt → retreinar → golden set → redeploy controlado). Drift
nunca é gatilho de rollback automático.

## 3. Concept drift (mudança de relação)

P(Y|X) muda: o mesmo input agora pede outra saída — pandemia, nova política, concorrente, regra de domínio, comportamento do usuário.

- Tipos: **súbito** (evento), **gradual**, **recorrente** (sazonal), **incremental**
  — recorrente pede feature de calendário; gradual pede retreino por janela.
- Detectores: rótulo atrasado, erro por coorte, calibração (previsto vs
  observado). Sem rótulo, proxy (§5).
- **Mudança silenciosa de provedor de LLM** é o caso mais perigoso: mesmo
  endpoint e nome, checkpoint trocado por trás — qualidade, estilo, tamanho,
  latência e preço mudam sem aviso. Sintoma: custo ou latência sobem, estilo
  muda, recusa ou JSON inválido sobe, e seu diff está vazio.
  - (a) eval fixo em cadência com score por data/versão — a curva é a história;
    (b) logar `model`/`system_fingerprint` (header) e alarmar em mudança;
    (c) pinar versão/data; (d) amostra humana; (e) custo/tokens por resposta é
    detector; (f) desconfiar de auto-update do provedor.
- Prompt também é conceito: versione prompt como artefato e trate como deploy (§8).

## 4. Feedback loop e degradação gradual

Sistema que decide e cuja decisão altera o dado futuro: recomendação, moderação, roteamento, preço, triagem.

- O erro se retroalimenta: o modelo só vê o que escolheu, não o rejeitado; a
  distribuição de treino reflete essas escolhas (viés de exposição,
  *survivorship bias*). Em LLM, só o caminho aceito vira dado: golden set de
  produção vira cópia do modelo.
- Defesas: exploração (fração aleatória, log do não-decisão), auditoria em
  amostra, cobertura do que o modelo nunca viu, retreino com dado coletado antes
  da decisão, e monitorar a **consequência** (retenção, ticket, escalada).
- Gradual não dispara limiar: use tendência (delta/semana, CUSUM) e revisão periódica.

## 5. Monitoring em produção

| Camada | Exemplos | Pergunta |
|---|---|---|
| sistema | latência p50/p95/p99, erro, timeout, throughput, memória, custo | de pé e no orçamento? |
| modelo | score de eval/juiz, schema, recusa, drift input/pred, calibração | a resposta ainda é boa? |
| negócio | conversão, retenção, ticket, aceite, retrabalho, custo/resolução | vale a pena para o usuário? |

**Proxy metrics** (rótulo não existe ou chega tarde): aceite/edição,
re-pergunta, abandono, escalada humana, schema inválido, tempo de conclusão,
custo por interação. Precisam de **validação** contra juiz/humano num período
rotulado: proxy é sinal adiantado com viés, não veredicto. Use 1–3 por tela.

**Alarmes**: métrica + limiar + janela + agregação + dono + ação, em config
versionada. p95 e fatias críticas pegam a cauda; *burn rate* evita piscar por
spike de 1 minuto. Alarme que ninguém age em um mês muda de limiar, dono ou
morre. Separe **aviso** (drift) de **página** (usuário afetado).

**Logging/observabilidade**: por request guarde `request_id`, versão de
prompt/modelo, input resumido, saída, latência, tokens, custo, erro, fingerprint
e flag de experimento. **PII** mascarada; input bruto só com retenção curta e
permissão. Amostre 1–5%, estratificado nas fatias críticas. Métrica sem versão
no log não é comparável.

## 6. Shadow deployment

Candidata recebe **cópia** do tráfego real; produção continua na atual e a saída
da sombra é registrada, não servida.

- **Ganho**: dados reais (inclui drift), custo/latência sob carga real, risco zero.
- **Custo/risco**: dobra tokens/compute; sombra assíncrona, fora do caminho
  crítico; PII pode vazar em log; prazo e escopo definidos (7 dias, 10%, N casos).
- **Comparação**: pareie por `request_id`; compare schema/validade, comprimento,
  custo, latência e qualidade (juiz + amostra humana nos divergentes).
  Divergência é fila de revisão, não erro.
- Shadow não substitui eval offline nem canary: valida que funciona no real,
  não que melhora a qualidade.

## 7. Canary / staged rollout

```
atual 100% -> canary 1% (janela curta) -> 5% -> 25% -> 100%
cada degrau: métricas §5 vs baseline; promove só se dentro da tolerância
```

- **Fração e sorteio**: hash estável de usuário/sessão (nunca por request), excluindo usuários sensíveis.
- **Promoção** (escrita antes): nada crítico fora da tolerância, custo/latência
  no teto, zero erro de guardrail, N mínimo por degrau.
- **Rollback**: regressão de qualidade, schema, custo, p95, guardrail ou negócio;
  automático para regressão dura, manual para sinal fraco.
- **Blast radius**: limitar a usuário/conta/geografia/tarefa; risco alto começa
  com dogfood e clientes opt-in.
- **Backtest antes**: candidata no tráfego gravado vs atual — regressão sem gastar degrau.
- **Rollback one-line**: flag para a versão anterior; um dono de promoção por degrau.

## 8. Checklist curto de rollout de prompt/modelo

1. Golden set congelado, baseline por fatia e gate offline passaram?
2. Prompt/modelo/parâmetros são artefato versionado e identificável?
3. Eval fixo rodará em cadência após o deploy (detecta drift e troca de provedor)?
4. Log tem versão, `request_id`, custo/latência e fingerprint?
5. Shadow rodou se o risco era alto — custo, PII, prazo definidos?
6. Canary em fração pequena, hash estável, degraus e janelas escritos?
7. Critérios de promoção e rollback numéricos, com dono e ação?
8. Rollback validado (flag anterior) antes do primeiro 1%?
9. Guardrails e negócio no mesmo painel do canary?
10. Achado virou item de golden set e caso de alarme?
