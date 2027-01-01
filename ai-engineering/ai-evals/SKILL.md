---
name: ai-evals
description: "Use when medindo qualidade de saída de LLM. Evals, juiz, regressão."
version: 1.0.0
author: Hermes Agent
license: MIT
tags: [evals, llm, qualidade, juiz, regressao, golden-dataset, ci]
metadata:
  hermes:
    tags: [evals, llm, qualidade, juiz, regressao, golden-dataset, ci]
    related_skills: [ai-rag-context, ai-guardrails, ai-cost-latency, roteamento-de-modelos]
---

# AI evals — medir antes de trocar prompt ou modelo

Eval é experimento, não opinião. A pergunta é sempre "mudou a qualidade para o
usuário final?" e a resposta é um número com slice, não uma impressão.

## When to Use

- Vou trocar prompt, modelo, temperatura, chunking ou recuperação e preciso saber
  se melhorou ou piorou.
- Alguém pede "avalie se a resposta está boa" ou "qual modelo acerta mais".
- Preciso de um teste de regressão para o pipeline de LLM rodar no CI.
- Quero construir ou revisar um juiz LLM (LLM-as-a-judge).

Detalhes e fórmulas: `references/frameworks-evals.md`.

## Checklist

1. **Defina a tarefa e o critério de sucesso** antes de escrever caso: o que é
   "certo" para o usuário, em uma frase verificável. Sem isso, a métrica vira
   preferência de quem escreveu o prompt.
2. **Monte o golden dataset estratificado** (não aleatório): casos reais ou
   realistas, com fatias explícitas — caminho feliz, casos de borda, entradas
   adversariais, categorias de usuário. Guarde entrada + referência + fatia.
   Mínimo útil: 30–50 casos; 100+ se vai decidir troca de modelo.
3. **Prefira métrica exata a semântica.** Extração, JSON, classificação, contagem:
   acerto/ exact-match / F1. Só use juiz ou embedding quando o alvo for texto
   livre. Métrica exata é replicável e barata; juiz é ruído com opinião.
4. **Calibre o juiz contra humanos** num subconjunto rotulado (~30–50 itens):
   concordância, viés de posição, viés de verbosidade, viés de auto-preferência.
   Se o juiz não reproduz o humano, ele mede o juiz — não o sistema.
5. **Escolha pairwise ou pointwise conforme a pergunta.** "Qual dos dois é
   melhor" (pairwise) para comparar variantes; "nota 1–5" (pointwise) para
   monitorar qualidade absoluta e cruzar limiar de regressão.
6. **Rode análise por fatia e por erro.** Agregado esconde regressão: um score
   estável pode ter trocado acertos por erros. Liste os 10 piores casos e o
   padrão que eles formam.
7. **Automatize como eval pipeline no CI / antes do deploy:** congelar dataset e
   prompt versionados, rodar contra a versão candidata, falhar se cair abaixo do
   limiar (ex.: -2 p.p. ou piora em fatia crítica). Registrar baseline.
8. **Human-in-the-loop onde o custo do erro é alto.** Juiz triagem; humano
   decide em amostra (auditoria) e nos casos de baixa confiança. Não automatize
   a decisão final de domínio sensível.
9. **Registre o resultado com data, modelo, versão de prompt e dataset.** Sem
   rastro, a próxima comparação não é comparável.

## Pitfalls

- **Testar no conjunto que inspirou o prompt** — overfitting de prompt. Guarde um
  holdout que nunca foi usado para ajustar.
- **Juiz com o mesmo modelo que gera** — auto-preferência infla a nota. Use outro
  modelo ou inverte posição/ordem dos candidatos em pairwise.
- **Só score médio** — sem slice e sem inspeção de erros, a média esconde a falha
  que importa.
- **Eval que não roda no CI** — vira planilha esquecida; a regressão entra em
  produção sem ninguém ver.
- **Golden dataset sintético e limpo demais** — o modelo vai bem e falha no real.
  Prefira casos reais anonimizados/com analogias fiéis.
- **Métrica sem definição de sucesso** — "faithfulness 0,8" não diz se está bom;
  fixe limiar antes de rodar.

## Referência

- `references/frameworks-evals.md` — golden dataset, métricas exatas vs
  semânticas, LLM-as-a-judge e vieses/calibração, pairwise vs pointwise, eval
  pipeline em CI, human-in-the-loop, erro/slice analysis.
