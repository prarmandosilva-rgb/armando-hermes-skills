# Frameworks de RAG e montagem de contexto

Base: AI Engineering (Chip Huyen) — o contexto é um orçamento finito; recuperar
bem é mais barato e mais eficaz que aumentar prompt.

## 1. Chunking

**Objetivo**: cada chunk deve ser uma unidade que faz sentido sozinha e cabe
numa resposta.

- **Estrutural primeiro**: cortar por título/seção/parágrafo/linha de tabela.
  Nunca cortar no meio de item de lista ou de tabela.
- **Tamanho**: 200–800 tokens é a faixa usual; comece em ~400 com overlap 10–20%
  (50–80 tokens). Documento técnico/normativo tende a chunk menor; narrativa a
  chunk maior.
- **Overlap**: só para não perder frase que atravessa a fronteira. Overlap alto
  infla índice, duplica resultado e polui o top-k.
- **Contexto preservado por chunk**: prefixe o chunk com `documento > seção >
  título` ou guarde metadado. Ajuda o embedding e permite a citação.
- **Chunk pequeno vs parent**: estratégia `small-to-big` — indexe o chunk
  pequeno para busca, devolva o trecho pai maior (janela) para gerar. Melhora
  recall e mantém contexto.
- **Tabelas e código**: bloco próprio, sem split; se grande, quebrar por linha
  com cabeçalho repetido.
- **Sensibilidade ao splitter**: teste 2–3 tamanhos no mesmo eval antes de fixar.
  Chunking errado é a causa mais comum de "a informação está no documento mas o
  modelo não acha".

## 2. Retrieval híbrido (BM25 + vetorial)

- **BM25 (léxico)**: forte em termo exato, sigla, código de erro, número, nome
  próprio, termo raro. Fraco em paráfrase e sinônimo.
- **Vetorial (denso)**: forte em paráfrase e intenção. Fraco em termo raro,
  número e correspondência literal.
- **Fusão**:
  - *Reciprocal Rank Fusion (RRF)*: `score = Σ 1/(k + rank_i)`, k≈60; não exige
    normalizar escalas. Boa escolha padrão.
  - *Normalização por lista*: min-max/ z-score dentro da própria consulta e soma
    ponderada (α). Precisa calibrar α com eval.
  - Nunca somar score bruto de BM25 com cosine.
- **Filtros antes do rank**: metadado (data, categoria, permissão, idioma) aplicado
  na busca, não depois — evita trazer o que não pode ser usado.
- **Embeddings**: fixe modelo e versão; trocar modelo exige reindexar tudo.
  Verifique se o modelo é multilíngue quando o corpus é pt-BR.
- **Índice**: bruto para milhares de chunks; HNSW/ANN acima de dezenas de
  milhares. Lembre que ANN é aproximado: recall do índice é teto do recall do
  sistema.
- **Diversidade**: MMR ou dedupe por similaridade para não devolver 5 parágrafos
  quase idênticos.

## 3. Reranking

- **Pipeline**: retrieve barato k=20–50 → rerank → corte top 3–8.
- **Cross-encoder** (ex.: modelos de rerank tipo bge-reranker, Cohere Rerank):
  lê query+doc juntos, mais preciso, mais caro; bom para top 50 → 8.
- **LLM como reranker**: lista numerada, pedir ordem ou nota; mais caro/lento,
  use se não houver cross-encoder bom no idioma.
- **Regra**: rerank não cria recall. Se o doc certo não está entre os k
  candidatos, nenhum reranker o salva. Meça `recall@k` do estágio inicial antes
  de investir no reranker.
- **Custo**: k grande no cross-encoder cresce linear; limite por orçamento de
  latência.

## 4. Query rewriting / decomposition

- **Reescrita**: consulta conversacional ("e o prazo disso?") → consulta
  autocontida usando as últimas trocas. LLM barato, saída curta, logar a
  consulta reescrita para auditar.
- **Decomposição**: pergunta composta ("compare A e B e diga o custo") → subperguntas
  independentes → recuperar para cada → sintetizar. Melhora recall em perguntas
  multi-entidade.
- **Expansão**: gerar sinônimos/variantes (Multi-Query) e fundir resultados por
  RRF. Cuidado com custo e com drift semântico.
- **HyDE**: gerar uma resposta hipotética e usá-la como query vetorial; ajuda em
  perguntas curtas contra corpus longo, pode inventar e trazer vizinhança errada.
- **Guardrails**: reescrita não pode mudar intenção nem introduzir entidade
  nova; valide e mantenha a query original como fallback.
- **Não reescrever** consulta já bem formada (ex.: termo técnico exato) — a
  expansão piora a precisão.

## 5. Montagem e compressão da janela de contexto

- **Orçamento explícito**: tokens de sistema + pergunta + contexto + folga de
  saída ≤ janela do modelo. Contexto é o primeiro a cortar, não a resposta.
- **Quantidade**: top 3–8 chunks costuma ser o ótimo; mais que ~10 compete com a
  instrução e ativa "lost in the middle" (modelo ignora o meio da janela).
- **Ordem**: mais relevante no início (e, se o modelo for fraco no meio, repetir a
  instrução no fim).
- **Formato de cada trecho**: cabeçalho com id/fonte + texto; separador claro;
  numeração estável para citação.
- **Compressão**: extrair só as sentenças/parágrafos que respondem (via pequeno
  modelo ou filtro lexical); sumarizar o que excede; nunca comprimir o chunk que
  sustenta a citação a ponto de perder a evidência.
- **Histórico**: janela deslizante + resumo rolante das trocas antigas; nunca
  reenviar todo o histórico.
- **Deduplicação**: chunks duplicados ou quase idênticos roubam espaço.

## 6. Citações e grounding

- **Instrução**: "Responda apenas com base no CONTEXTO. Se não houver evidência,
  diga que não encontrou. Cite a fonte como [n] para cada afirmação."
- **IDs estáveis**: cada trecho entra com `[1] ... [2] ...`; a resposta cita
  `[n]`; o renderizador resolve para documento/URL.
- **Validação pós-geração**: toda citação presente na resposta existe no contexto?
  A frase é suportada pelo trecho citado? (checagem barata por sobreposição ou
  juiz). Citação inválida → remover ou reprocessar.
- **Abstenção é resultado válido**: taxa de "não encontrei" entra no eval; se for
  alta demais, o problema é retrieval.
- **Conflito de fontes**: ordenar por autoridade/data e mostrar as duas quando
  divergirem; não deixar o modelo escolher sozinho em domínio sensível.

## 7. Avaliar: retrieval vs geração

**Retrieval (com conjunto rotulado query → docs relevantes):**

- `recall@k = docs relevantes recuperados nos k / total de relevantes na base`.
- `precision@k` (útil quando há pouco ruído aceitável).
- `MRR` = média de `1/rank` do primeiro relevante; bom quando há um único doc certo.
- `nDCG@k` = ganho descontado por posição; melhor quando relevância é graduada.
- `hit@k` = fração de queries com pelo menos um relevante no top-k (sinal simples).
- Meça em **cada estágio**: inicial (BM25, vetorial, híbrido), pós-rerank, pós-corte.

**Geração:**

- `faithfulness / groundedness`: fração de afirmações suportadas pelo contexto
  recuperado (juiz com rubrica ou verificação por citação).
- `answer relevance` / aderência à pergunta.
- `correctness` contra referência, quando existir golden answer.
- `context precision/recall` (RAGAS-like): precisão = o que foi injetado era
  relevante; recall = cobriu o necessário.
- Taxa de abstenção, tamanho de resposta, latência e custo.

**Diagnóstico rápido**:

| Sintoma | Provável causa |
|---|---|
| acerto baixo mesmo com doc certo no contexto | geração/instrução ou modelo |
| doc certo fora do top-k | chunking, query ou retriever |
| doc certo no top-k mas fora do contexto final | corte/compressão/orçamento |
| resposta correta com citação errada | prompt de citação / validação |
| melhora no prompt e volta depois | eval não segregou retrieval |

**Regra de regressão**: ao trocar qualquer peça, rode os dois lados (retrieval e
geração) e guarde a matriz por pergunta; mudança que melhora score global e
piora fatia crítica não é ganho.
