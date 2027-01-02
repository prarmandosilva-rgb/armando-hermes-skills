---
name: ai-rag-context
description: "Use when montando retrieval/contexto para LLM. RAG, chunking, rerank."
version: 1.0.0
author: Hermes Agent
license: MIT
tags: [rag, retrieval, contexto, chunking, reranking, citacao, grounding]
metadata:
  hermes:
    tags: [rag, retrieval, contexto, chunking, reranking, citacao, grounding]
    related_skills: [ai-evals, ai-guardrails, ai-cost-latency, defuddle]
---

# RAG e contexto — responder com fonte, não com memória do modelo

O modelo só sabe o que está no contexto. A qualidade da resposta é limitada
pela qualidade do que foi recuperado e de como foi montado.

## When to Use

- Vou construir/ajustar busca e injeção de documentos para um LLM (RAG, base de
  conhecimento, "responda só com base nestes arquivos").
- A resposta inventa, ignora a fonte ou cita errado.
- Preciso decidir chunking, retriever, reranking ou compressão de contexto.
- Quero medir se o problema está no retrieval ou na geração.

Detalhes e fórmulas: `references/frameworks-rag-contexto.md`.

## Checklist

1. **Defina a pergunta que o sistema precisa responder e a fonte autorizada.**
   RAG para pergunta de uma frase é diferente de RAG para resumo de contrato.
2. **Chunking pelo sentido, não por caractere.** Respeite título/seção/parágrafo;
   200–800 tokens com overlap 10–20% é ponto de partida. Preserve metadado
   (título, caminho, seção) em cada chunk — é o que permite citar e filtrar.
3. **Recuperação híbrida**: BM25 (exato, sigla, código, número) + vetorial
   (paráfrase). Funda por Reciprocal Rank Fusion ou normalize scores; não
   compare score de BM25 com cosine.
4. **Rerank depois do recall.** Traga k=20–50 candidatos baratos e reordene os
   top 3–8 com cross-encoder ou LLM barato. Rerank só melhora se o recall já
   contém a resposta.
5. **Reescreva/decomponha a query** quando ela é conversacional, longa ou
   multi-parte: extrair palavras-chave, gerar variantes, quebrar em subperguntas.
6. **Monte a janela com orçamento**: top-k final pequeno (3–8), deduplicado,
   ordenado por relevância, com cabeçalho de fonte; corte/ resuma o que não cabe.
   Contexto demais piora precisão e custa.
7. **Obrigue grounding**: instrução de responder só com o contexto, admitir
   "não encontrei" e citar `[fonte]` por trecho. Valide citações contra o texto.
8. **Avalie separado**: retrieval primeiro (recall@k, MRR, nDCG com conjunto
   rotulado), depois geração (faithfulness/aderência ao contexto, correção,
   taxa de "não sei"). Se o ouro não está no top-k, não mexa no prompt.
9. **Registre queries reais que falharam** e virem casos de eval de regressão.

## Pitfalls

- **Chunk que corta a resposta no meio** — overlap ajuda, mas só chunk estrutural
  resolve. Tabela/lista precisa ficar inteira.
- **Só vetorial** — perde ID, número, nome raro e termo técnico que BM25 acha de
  primeira.
- **Top-k gigante "para garantir"** — mais ruído, mais custo, mais distração
  (lost-in-the-middle). Se o top 5 não tem, o problema é retrieval, não janela.
- **Confiar no score do embedding como relevância** — compare só dentro do mesmo
  modelo/consulta; para decisão de corte, calibre limiar com rótulos.
- **Citar sem validar** — modelo inventa citação plausível; confira se o trecho
  citado existe e sustenta a frase.
- **Avaliar resposta sem isolar retrieval** — prompt novo mascara retrieval ruim
  por um turno e o erro volta na pergunta seguinte.

## Referência

- `references/frameworks-rag-contexto.md` — chunking, retrieval híbrido
  BM25+vetorial, reranking, query rewriting/decomposition, montagem e compressão
  de contexto, citações/grounding, avaliação de retrieval vs geração.
- `references/context-budgeting-fewshot.md` — orçamento de janela por
  prioridade, seleção dinâmica de few-shot (k-NN/MMR), pipeline Retrieve &
  Rerank e medição por ablação.
