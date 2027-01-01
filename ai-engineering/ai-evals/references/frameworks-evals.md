# Frameworks de evals para LLM

Base: princípios de AI Engineering (Chip Huyen) — avaliação é o gargalo real de
sistemas com LLM, porque o output é aberto e a métrica precisa ser construída
junto com o produto.

## 1. Golden dataset

- **Origem**: casos reais do uso, anonimizados; depois casos sintéticos derivados
  dos reais para cobrir fatias raras. Nunca só sintético "de laboratório".
- **Estrutura de cada item**: `id`, `input`, `reference` (quando houver),
  `slice`/`category`, `difficulty`, `expected_behavior` (critério textual),
  origem e data.
- **Estratificação** (o ponto que mais importa): caminho feliz, borda de formato
  (vazio, muito longo, idioma misto), adversarial (prompt injection, pergunta
  ambígua), fatias de usuário/negócio, casos onde a resposta certa é "não sei".
- **Tamanho**: 30–50 dá sinal para iterar prompt. 100–300 para escolher modelo
  ou comparar arquitetura. Mais que isso só com amostragem estatística definida.
- **Curadoria**: cada item tem um "porquê" — o que ele testa. Item sem critério é
  peso morto.
- **Versionamento**: dataset é artefato versionado (git/LFS), nunca editado no
  meio de uma comparação. Separe `dev` (onde você ajusta) de `holdout` (só
  relatório).
- **Contaminação**: verifique se o caso não está no treino do modelo; em dúvida,
  crie variantes paráfrase.

## 2. Métricas exatas vs semânticas

**Exatas (primeira escolha quando o alvo é discreto):**

| Alvo | Métrica |
|---|---|
| classificação / roteamento | accuracy, matriz de confusão, F1 por classe |
| extração de campos | exact match por campo, precision/recall por campo |
| JSON/schema | validade (parse + schema), taxa de campos obrigatórios |
| geração estruturada | edit distance / BLEU-ish (fraco), melhor: exatidão de campos |
| recuperação (ver ai-rag-context) | recall@k, MRR, nDCG |
| código | execução de testes (pass@k) |

Exata é barata, determinística e auditável. Só desista quando não existe resposta
canônica.

**Semânticas / abertas:**

- **Juiz LLM** com rubrica (ver §3).
- **Similaridade semântica** (embedding cosine): barata, mas não entende negação,
  números nem se a resposta é correta — use como triagem, não como veredicto.
- **Métricas de referência** (ROUGE/BLEU/BERTScore): medem sobreposição, não
  verdade. Aceitáveis em resumo/tradução com referência múltipla; ruins para
  factualidade.
- **Métricas de comportamento**: taxa de recusa, taxa de "não sei", tamanho de
  resposta, latência, custo por resposta — entram no mesmo relatório.

**Regra**: uma métrica por pergunta de produto; métricas secundárias só para
diagnóstico. Combinar 12 métricas sem peso definido produz um número que não
decide nada.

## 3. LLM-as-a-judge: rubrica e vieses

**Rubrica boa** tem: critério nomeado, definições operacionais, escala curta
(1–3 ou binário) com descrição de cada nível, exemplos âncora (few-shot) por
nível, e campo de justificativa antes da nota. Peça a nota em formato estruturado
(ex.: JSON `{razao, nota}`) para poder validar.

Critérios típicos: correção factual, aderência à instrução, completude,
concisão/estilo, segurança.

**Vieses conhecidos e mitigação:**

| Viés | Sintoma | Mitigação |
|---|---|---|
| posição | prefere o primeiro/segundo candidato | rodar nas duas ordens e agregar (ou permutar) |
| verbosidade | resposta longa ganha | penalizar explicitamente ou exigir concisão na rubrica; controlar por tamanho |
| auto-preferência | mesmo modelo se dá nota maior | juiz de outra família/modelo; calibração obrigatória |
| autoridade/tom | aceita confiante e errado | exigir verificação contra referência/fonte |
| leniência | quase tudo "satisfatório" | escala mais estreita, exemplos negativos, forçar escolha |
| formato | nota influenciada por JSON vs prosa | fixar formato de saída do candidato |

**Calibração**: rotule 30–50 itens com humano (idealmente 2 anotadores e
acordo). Compare: concordância bruta, Cohen's kappa, correlação por item, casos
de discordância. Ajuste rubrica/exemplos até concordância aceitável. Reporte o
erro do juiz junto do score. Recalibre quando trocar de modelo juiz.

**Custo**: juiz é chamada de LLM; use modelo médio, cache por hash de input,
amostragem quando o dataset é grande e amostragem total nas fatias críticas.

## 4. Pairwise vs pointwise

- **Pairwise (A vs B)**: pergunta "qual resposta é melhor (com tolerância a
  empate)?" — mais sensível e mais barato por decisão; ideal para comparar duas
  variantes (prompt A vs B, modelo A vs B). Vira taxa de vitória + IC
  (bootstrap). Cuidado: viés de posição → sempre rodar invertido; empates são
  informação, não ruído.
- **Pointwise (nota absoluta)**: dá score comparável entre execuções no tempo;
  serve para baseline, monitoramento e limiar de regressão. Precisa de rubrica
  bem ancorada ou o número deriva entre rodadas.
- **Combinado**: pointwise para o gate (limiar), pairwise para decidir entre
  candidatos. Pairwise não responde "está bom?", só "está melhor que".
- **Quando há referência**: prefira comparação contra a referência (acerto/falha)
  a A vs B; é menos subjetivo.

## 5. Eval pipeline em CI / regressão

```
dataset versionado + prompts versionados + modelo fixo
   -> runner (N itens, paralelo, retries, cache por hash)
   -> scorers (exatos + juiz calibrado)
   -> agregado por slice + lista dos piores casos
   -> gate: falha se score global < baseline - tolerância
            ou se qualquer slice crítica cair além do limite
   -> relatório (JSON/HTML): baseline, candidato, deltas, IDs que pioraram
```

- **Baseline congelado**: guarde scores por slice da última versão aprovada.
- **Tolerância explícita**: ex. -1 p.p. global, 0 piora em fatias críticas.
  Sem tolerância, flutuação de amostra dispara alarme falso.
- **Determinismo possível**: temperatura 0 onde fizer sentido, seed fixa, cache
  para não pagar duas vezes; aceite variância e rode N>1 em casos sensíveis.
- **Regressão por diff**: além do score, compare a lista de IDs que mudaram de
  status; revisar os 5–10 piores é onde mora o diagnóstico.
- **Eval online como segunda camada**: feedback do usuário (aceite, correção,
  troca de resposta), taxa de sucesso da tarefa, custo/latência por resposta.
  Offline mede o que você pensou; online mede o que acontece.
- **Nunca** deixar o CI chamar API sem orçamento: limite de custo por rodada e
  falha explícita ao estourar.

## 6. Human-in-the-loop

- Humanos são a **régua**, não o loop de cada requisição.
- Use humano para: (a) rotular o golden set; (b) calibrar o juiz; (c) auditar
  amostra estratificada da produção; (d) decidir casos que o modelo marca como
  ambíguos/baixa confiança.
- Fluxo típico: juiz/classificador triagem → humano só no incerto + amostra
  aleatória de auditoria → discordâncias voltam para o dataset.
- Registre por anotador (evita viés de um único revisor) e meça acordo
  inter-anotador — se humanos discordam, o critério ainda não está definido.

## 7. Análise de erro e por fatia (slice analysis)

- **Sempre abra o agregado**: tabela `slice × metrica`; procure fatias com N
  pequeno e score instável vs fatias com queda real.
- **Taxonomia de erros**: agrupe os piores casos em 5–8 causas (ex.: "ignorou
  restrição numérica", "JSON inválido", "alucinou fonte", "recusou indevidamente").
  Contar causa é mais útil que listar caso.
- **Erro crítico ≠ erro médio**: separar `failure severity` — erro que quebra a
  tarefa (JSON inválido) pesa mais que erro cosmético (estilo).
- **Triangulação**: se um caso falha consistentemente, confirme com humano antes
  de culpar o modelo — pode ser bug no scorer ou item mal rotulado.
- **Registro de regressões**: cada correção de prompt deve virar item de dataset
  (é o teste que impede o bug de voltar).

## 8. Checklist de revisão de um eval

1. Critério de sucesso escrito antes dos casos?
2. Dataset estratificado, versionado, separado de holdout?
3. Métrica exata usada onde caberia?
4. Juiz calibrado contra humano, com viés de posição/verbosidade tratado?
5. Slice + piores casos no relatório?
6. Gate com tolerância e baseline no CI?
7. Custo e latência por rodada medidos?
8. Amostra humana de auditoria definida?
