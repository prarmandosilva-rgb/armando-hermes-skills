---
name: ai-monitoring-rollout
description: "Use when deploy de modelo/prompt, canário ou drift em produção."
version: 1.0.0
author: Hermes Agent
license: MIT
tags: [monitoramento, drift, rollout, canary, shadow, producao]
metadata:
  hermes:
    tags: [monitoramento, drift, rollout, canary, shadow, producao]
    related_skills: [ai-evals, ai-rag-context, ai-guardrails, ai-cost-latency]
---

# AI monitoring e rollout — o modelo que acerta offline pode falhar em produção

Sistema de ML/LLM se degrada sozinho: o mundo muda, o input muda e o provedor
por trás do mesmo endpoint pode mudar. Monitorar é medir o que o usuário recebe,
não só se o container está de pé; rollout é trocar em fatia pequena, com critério
de volta pronto antes de subir.

## When to Use

- Vou trocar prompt, modelo, provedor, temperatura ou chunking em produção.
- Alguém pergunta "por que a qualidade caiu?" ou "deu para ver que o modelo mudou".
- Preciso de alarme e limiar para drift de entrada, custo, latência ou qualidade.
- Vou montar shadow deployment ou canary e preciso do critério de promoção/rollback.
- Métrica de infra está verde e o usuário reclama no slack.

Teoria, testes estatísticos e variações: `references/drift-e-rollout.md`.

## Checklist

1. **Separe três planos de métrica**: sistema (latência p95, 5xx, timeout, custo),
   modelo (score de eval, schema, recusa, drift) e negócio (conversão, retenção,
   ticket, retrabalho). Infra verde com negócio vermelho é sintoma de drift.
2. **Instrumente input e output**: features (comprimento, idioma, intenção,
   embeddings amostrados), tokens, custo, versão de prompt/modelo, `request_id`.
   Sem baseline histórico do input não existe drift — só impressão.
3. **Meça drift contra baseline congelado**: K-S ou PSI por feature/tópico com
   limiar escrito (ex.: PSI > 0,2). Drift de entrada é aviso para investigar, não
   rollback — confirme se é mundo novo ou bug de ingestão.
4. **Assuma concept drift silencioso do provedor**: mesmo endpoint/nome pode
   servir outro checkpoint, mudando qualidade, estilo e custo sem aviso. Rode
   eval fixo em cadência, guarde `model`/`system_fingerprint`, trate troca de
   versão como deploy.
5. **Use proxy quando não há rótulo**: aceite/edição, retry, escalada humana,
   abandono, schema inválido, tempo de conclusão. Proxy precisa de validação
   contra juiz/humano e é sinal, não veredicto.
6. **Alarme com limiar, janela, dono e ação** — p95 e fatia crítica, não média;
   separe aviso (drift) de página (usuário afetado).
7. **Shadow para candidato arriscado**: espelhe tráfego real, registre a saída
   sem servir ao usuário, compare por `request_id` (schema, custo, latência,
   juiz + amostra humana). Pague os tokens duplicados; shadow tem prazo e escopo.
8. **Canary/staged com blast radius explícito**: 1% → 5% → 25% → 100%, hash
   estável de usuário, janela por degrau, critério de promoção e rollback
   escritos; rollback one-line validado antes do 1%.
9. **Rollback primeiro, diagnóstico depois** em regressão clara: versão anterior
   comutável por flag. Não misture troca de modelo e de prompt no mesmo canary.
10. **Feche o loop**: regressão vira item de golden set e caso de alarme;
    registre data, versão, fatia e quem promoveu ou voltou.

## Pitfalls

- **Monitorar só infraestrutura** — CPU, 5xx e uptime verdes enquanto a resposta
  degrada. Sem métrica de qualidade em produção, não há monitoring.
- **Baseline que se atualiza sozinho** — a referência acompanha o atual e drift
  vira sempre zero. Baseline é artefato versionado e revisado.
- **Confiar no nome do modelo como contrato** — provedor troca checkpoint atrás
  do mesmo alias; silêncio na API não é estabilidade.
- **Drift sem limiar nem dono** — ou dispara toda semana e é ignorado, ou nunca
  dispara porque o limiar foi escolhido de olho.
- **Canary sem rollback pronto** — "voltar" exige republicar o prompt antigo na
  mão; isso é deploy normal, não canary.
- **Shadow esquecido ligado** — 100% do tráfego por tempo indeterminado dobra
  custo e grava PII em log de candidata.
- **Feedback loop não percebido** — o modelo altera o dado que o alimenta e o
  erro se retroalimenta; monitore a consequência, não só a predição.
- **Proxy sem validação** — clique e aceite têm viés; sem correlação com
  humano/juiz, o proxy mede o usuário, não a qualidade.

## Referência

- `references/drift-e-rollout.md` — por que sistemas degradam, data drift vs
  concept drift (incluindo troca silenciosa de provedor), feedback loop,
  métricas de sistema/modelo/negócio e proxy, alarmes, logging, shadow
  deployment, canary/staged rollout e checklist de rollout de prompt/modelo.
