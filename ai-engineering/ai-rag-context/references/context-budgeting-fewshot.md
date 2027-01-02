# Orçamento de janela, few-shot dinâmico e Retrieve & Rerank

Base: Prompt Engineering for LLMs (Berryman & Ziegler) e Hands-On Large Language
Models (Alammar & Grootendorst) — a janela é um orçamento finito e cada token
inerte (exemplo, chunk irrelevante) disputa espaço com o que responde.

## 1. A janela como recurso escasso

- **Estouro é silencioso**: o modelo corta o fim ou ignora o excedente; não
  levanta erro. Conte tokens no cliente antes de chamar: `system + instrução +
  few-shot + contexto + histórico + pergunta + MAX_OUTPUT ≤ janela`
  (ex.: 8k → mire em 80–85% de ocupação real).
- **Sinais de estouro**: resposta truncada no meio, erro de API por
  comprimento, número de tokens de prompt cresce sem elevar o acerto, custo por
  resposta subindo sem ganho medido.
- **Degradação por excesso**: acima de ~10 trechos, recall do contexto cai;
  trecho irrelevante funciona como distrator e o modelo passa a copiar detalhe
  que não responde. Mais contexto ≠ mais acerto.
- **Lost in the middle**: a atenção é mais forte no começo e no fim da janela.
  O trecho decisivo colocado no meio pode ser ignorado; o primeiro trecho e a
  reafirmação da instrução no fim pesam mais.
- **Regra**: se o top 5 não tem a resposta, o problema é retrieval, não janela.

## 2. Orçamento de contexto por prioridade

- **Tiers (do que nunca sai ao que sai primeiro)**: 1) instrução de sistema e
  restrições de segurança; 2) pergunta atual; 3) trecho que sustenta a citação;
  4) exemplos few-shot; 5) contexto recuperado secundário; 6) histórico antigo.
  Corte de baixo para cima, sempre.
- **Reserva de saída é intocável**: defina `MAX_OUTPUT` antes de montar o
  prompt; o restante é o teto do entrada. Nunca deixe a saída ser cortada para
  caber mais um chunk.
- **Hard budget**: soma fixa em tokens por tier (ex.: few-shot ≤ 15%, contexto
  ≤ 45%, histórico ≤ 15%, reserva de saída 20%). Excedeu o teto → não entra,
  mesmo que seja "quase relevante".
- **Soft budget**: o teto é alvo, não corte cego; permite trocar um slot mais
  fraco por um trecho de evidência mais forte, ou encolher exemplo antes de
  descartar o chunk que cita.
- **Quem corta primeiro**: histórico antigo (resumir), few-shot redundante
  (manter 2–3), chunks de baixa pontuação, depois compressão do trecho (extrair
  só a frase que responde). Instrução e pergunta nunca são comprimidas.
- **Corte por relevância, não por chegada**: rankear antes de preencher slots;
  nunca truncar o meio de um chunk no limite de tamanho — corte inteiro.
- **Registrar a ocupação**: logue tokens por tier e quantos candidatos foram
  descartados por orçamento; é sinal de eval, não ruído.

## 3. Seleção dinâmica de few-shot

- **Dinâmico > fixo**: em vez de exemplos fixos, selecione os k exemplos mais
  próximos da pergunta atual (k-NN no embedding da tarefa) em tempo de consulta.
  Ajuda quando o domínio tem formatos ou vocabulários variados.
- **Similaridade sozinha colapsa a diversidade**: os 3 vizinhos costumam ser
  quase idênticos; use MMR (ou um penalizador de similaridade par a par) para
  variar a cobertura e pegar casos de borda, não só o caso típico.
- **Rótulo correto e formato idêntico**: o exemplo é contrato de formato para o
  modelo; um exemplo com raciocínio a mostrar molda o estilo. Mantenha a mesma
  estrutura de entrada/saída nos selecionados.
- **Quando zero-shot vence**: tarefa bem especificada, instrução já clara, ou
  modelos grandes com boa obediência. Exemplos ampliam superfície de imitação
  (e de viés); teste com e sem antes de assumir ganho.
- **Ordem importa**: viés de recência faz o último exemplo (ou uma sequência
  repetitiva) dominar a resposta; espalhe rótulos, não agrupe todos do mesmo
  tipo no fim. Rotacione a ordem no eval para medir estabilidade.
- **Custo**: cada exemplo paga tokens em toda chamada; 2–4 exemplos é o
  intervalo usual. Vale sempre comparar contra zero-shot e contra instrução
  mais explícita.
- **Few-shot não substitui retrieval**: exemplo ensina formato; fato vem do
  contexto. Não use exemplo como "conhecimento".

## 4. Pipeline Retrieve & Rerank

```text
query → bi-encoder (barato, top 30–50) → cross-encoder (preciso, top 3–8)
      → corte por orçamento → montagem com cabeçalho [n] + fonte
```

- **Estágio 1 (bi-encoder/BM25 híbrido)**: máxima cobertura, baixa latência;
  aqui se garante o `recall@k` do candidato. k grande é intencional.
- **Estágio 2 (cross-encoder)**: lê query+documento juntos; reordena com
  precisão muito maior, custo cresce com k. Limite k pelo orçamento de latência.
- **Estágio 3 (corte)**: pegue top 3–8, deduplique, respeite o tier de contexto
  do orçamento (seção 2). O corte é decisão de relevância, não de posição bruta.
- **Estágio 4 (montagem)**: numeração estável `[n]`, cabeçalho com fonte,
  separador claro, mais relevante no início; reafirme a instrução de grounding
  no fim se o modelo for fraco.
- **Trade-offs**: latência (rerank é o custo dominante em k alto), custo por
  embedding/armazenamento, complexidade operacional de dois modelos. Comece com
  rerank só se `recall@50` justificar — rerank não cria recall.

## 5. Como medir a qualidade da montagem

- **Ablação é o teste principal**: desligue cada camada (sem rerank, sem
  few-shot, metade do top-k, histórico zerado) e compare no mesmo conjunto
  rotulado. Se remover uma peça não piora o score, a peça é custo puro.
- **Recall@k por estágio**: recebido (pós-bi-encoder), pós-rerank, pós-corte.
  A queda entre estágios aponta onde o orçamento está matando a resposta.
- **Faithfulness / groundedness**: fração de afirmações suportadas pelo trecho
  citado; cai quando há distrator na janela. Combine com taxa de citação
  inválida.
- **Context precision/recall**: o que foi injetado era relevante? cobriu o
  necessário? Trecho irrelevante injetado é sinal de tier mal ajustado.
- **Sensibilidade a posição**: rode a mesma pergunta com o trecho decisivo no
  início, no meio e no fim; a queda no meio quantifica o lost-in-the-middle do
  seu modelo.
- **Corte por orçamento**: quantas vezes o trecho que sustentava a resposta foi
  descartado; se frequente, o tier de contexto está pequeno demais.
- **Custo e latência por resposta** entram na tabela — ganho de 2 pontos com
  +40% de tokens raramente paga.

## 6. Checklist

1. **Conte tokens antes de chamar**: cada tier com teto explícito, `MAX_OUTPUT`
   reservado, ocupação logada.
2. **Priorize por tier e corte de baixo para cima**: histórico → few-shot
   redundante → chunk fraco; instrução e pergunta nunca saem.
3. **Corte chunk inteiro**, nunca no meio de frase/lista/tabela; deduplique
   antes de preencher slots.
4. **Ordene por relevância**: melhor trecho no início; reafirme a instrução no
   fim se necessário.
5. **Few-shot dinâmico com diversidade** (k-NN + MMR), 2–4 exemplos, e sempre
   comparado a zero-shot.
6. **Pipeline em dois estágios**: bi-encoder k alto → cross-encoder → top 3–8;
   meça `recall@k` de cada estágio.
7. **Ablação** antes de manter qualquer camada; ganho marginal que custa
   tokens/latência é regressão.
8. **Meça a posição** do trecho decisivo (início/meio/fim) e a taxa de descarte
   por orçamento.
9. **Diagnostique**: se o ouro não está no top-k pós-retrieval, mexa no
   retriever; se está no top-k mas fora da janela, mexa no orçamento/corte.
