---
name: ai-cost-latency
description: "Use when LLM está caro ou lento. Cache, cascade, batching, TTFT."
version: 1.0.0
author: Hermes Agent
license: MIT
tags: [custo, latencia, llm, cache, routing, batching, tokens, inferencia]
metadata:
  hermes:
    tags: [custo, latencia, llm, cache, routing, batching, tokens, inferencia]
    related_skills: [caveman, roteamento-de-modelos, ai-evals, ai-rag-context]
---

# AI cost & latency — cortar token e espera sem perder qualidade

Custo e latência são features. Otimize medindo, e sempre contra um eval de
qualidade — barato que erra não é barato.

## When to Use

- Uma chamada/pipeline de LLM pesa no custo ou na espera e preciso reduzir.
- Vou escolher entre modelo grande, modelo pequeno, cache ou streaming.
- Quero medir ou revisar TTFT/TPOT/E2E/throughput de uma aplicação com LLM.

Complementa `roteamento-de-modelos` (infra, Jev e `freellmapi` da VPS) e
`caveman` (forma da resposta). Aqui é a **otimização da inferência** em si:
`references/otimizacao-inferencia.md`.

## Checklist

1. **Meça antes**: tokens de entrada/saída, custo por requisição, TTFT, TPOT,
   E2E e throughput, segmentados por rota/tarefa. Sem baseline não se prova
   ganho.
2. **Ataque primeiro o que se repete**: prompt de sistema estável = prefixo
   cacheável (prompt/KV cache, prefix reuse). Estabilidade de prefixo vale mais
   que desconto de token.
3. **Corte o contexto** antes de cortar o modelo: deduplicar chunks, orçar janela,
   remover histórico antigo, comprimir documento. Ver `ai-rag-context`.
4. **Limite output tokens**: instrução de concisão, `max_tokens`, schema curto,
   corte de listas longas. Saída é o token mais caro e o mais lento (TPOT).
5. **Escolha o menor modelo que passa no eval** (ver `ai-evals`). Cascata:
   modelo barato primeiro → escalada para o grande só quando o barato falha ou
   o caso é flagrado como complexo. Nunca cascata sem medir qualidade por fatia.
6. **Aproveite paralelismo**: chamadas independentes em paralelo; batching para
   trabalho em lote offline (não para chat interativo); streaming quando o
   usuário percebe o primeiro token (reduz latência percebida, não E2E).
7. **Cache de respostas** por hash normalizado de entrada quando o conteúdo é
   determinístico e repetitivo; definir invalidação.
8. **Técnicas de modelo onde fizer sentido**: quantização (menos memória, mais
   vazão, possível perda), destilação de um caso estreito, modelo menor
   fine-tuned. Só depois de esgotar prompt/cache/contexto.
9. **Valide a mudança no eval e no painel de custo/latência**: ganho de custo com
   queda de qualidade em fatia crítica é regressão. Registrar tradeoff.

## Pitfalls

- **Otimizar sem eval** — troca de modelo barato quebra silenciosamente; o
  custo cai e o usuário corrige a resposta na mão.
- **Prompt mutável quebrando o prefix cache** — timestamp, id aleatório ou
  ordenação instável no início do prompt anula o cache a cada chamada.
- **Cascata que sempre escala** — se o classificador de complexidade é frouxo,
  paga-se o modelo barato + o caro, e a latência soma.
- **Batching no caminho interativo** — fila de batch destrói TTFT; batch é para
  offline/eval.
- **Streaming como otimização de custo** — não reduz token nenhum; reduz só a
  espera percebida.
- **Contexto gigante "porque a janela aguenta"** — custo de entrada e atenção do
  modelo caem com ruído (lost-in-the-middle).
- **Quantizar/destilar sem benchmark de qualidade no seu domínio** — métrica
  genérica não cobre a fatia que importa.

## Referência

- `references/otimizacao-inferencia.md` — TTFT/TPOT/E2E/throughput, prompt/KV
  caching e prefix reuse, routing/cascade, batching, streaming, quantização e
  destilação, poda de contexto e output tokens, tradeoff custo × latência ×
  qualidade.
