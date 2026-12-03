# Harness da SD — estrutura que o modelo pequeno segue

O gerador de produção é um modelo pequeno e barato (Gemini Flash Lite via
OpenRouter; `SD_MODEL` vazio no container). Modelo pequeno não cria bem do zero,
mas segue molde. O papel do agente (modelo grande) é construir o **harness** —
estrutura, critérios e exemplos — para o pequeno decidir dentro de parâmetros.
"A IA decide" significa: decide **dentro** dos parâmetros dados, como um bom
professor que conhece a BNCC, a matéria, a idade e o tempo disponível.

## As cinco peças

1. **Planejamento antes das aulas** (campo interno, o professor não vê): por
   fase — `fase`, `aulas`, `momento_3mp`, `atividade_central`, `habilidades`,
   `por_que` (justificativa do número de aulas). As aulas são escritas a partir
   dele; o servidor confere aulas × planejamento.
2. **Estrutura das aulas** (modelo do Armando):
   - Problematização, normalmente 2: aula 1 traz o problema; aula 2 continua o
     problema se faltar algo E organiza equipes, papéis e orientações.
   - Fundamentos, normalmente 2.
   - Construção: **varia**, decidida pela IA conforme componente e protótipo, na
     escala do Ensino Médio — Humanas tende a menos, Exatas médio, Técnico um
     pouco mais. Sem tabela de números: o projeto é inédito e não há
     previsibilidade; a calibração vem de exemplos + testes reais.
   - Teste: 1 aula própria, depois da construção (construção bem feita deixa só
     ajustes).
   - Socialização e avaliação: 1, a última.
3. **Especificidade e encadeamento**: cada ponto nomeia algo concreto
   (experimento, autor, número, pergunta, material); aulas ligadas por entregas
   (tarefa/ficha de uma aula usada na seguinte); em toda aula de construção uma
   pergunta do professor que retoma o conceito; a BNCC Computação aparece no
   passo em que acontece.
4. **Tabela de partes na aula de construção**: Parte | Como representa |
   Material (lista de itens do inventário). Substitui contagem de peças por
   ponto. O servidor confere só se todo material da tabela está na lista da SD.
5. **Biblioteca de exemplos por área** (Humanas, Exatas, Técnico), escritos com
   o inventário real e revisados pelo Armando antes de entrar. A área vem de
   `_area_do_componente` (CHS, CNT, MAT, LGG, TP). Atual (v17): **seis arquivos,
   dois por área** — `{chs,cnt,tp}_{a,b}.json` — e o par da mesma área tem ritmos
   de construção **diferentes** (CHS 2 e 3; CNT 3 e 4; TP 4 e 3).
   `_EXEMPLOS_POR_AREA` mapeia área → lista de arquivos; `_bloco_exemplo(area)`
   injeta os dois completos da área e os outros quatro em resumo.

O código cobra só invariantes: 4 fases na ordem, teoria antes da construção e
nunca cortada, 1 aula de teste após a construção, socialização por último,
coerência produto ↔ partes ↔ passos ↔ materiais. Regras de contagem (proporção
fixa, mínimo de pontos, fórmula por peça) não entram. A única regra de
quantidade que fica é **todas as aulas com o mesmo número de pontos = retry**
(`_validar_pontos_iguais`, só com ≥5 aulas): é exatamente o erro que o Armando
apontou, e não impõe mínimo nem faixa (1 ou 2 pontos podem estar certos).

## Alavancas que funcionaram com o modelo pequeno (medido)

- **Exemplo no system prompt sozinho não muda o ritmo.** Com os três exemplos
  (1, 2 e 3 aulas de construção) o modelo saiu com 3 aulas de construção em
  História, Química e Programação. O que mudou o comportamento foi uma **régua
  explícita no user prompt** (`_ritmo_da_area`): "o exemplo desta área (nome,
  N partes) usou X aulas de construção + 1 de teste; compare o SEU protótipo:
  parecido, o mesmo; mais complexo, +1; mais simples, −1; diga a comparação em
  `por_que`". Depois disso: História 1+1 (7 aulas), Química 2+1 (8). É
  referência relativa, não número fixo — e o `por_que` deixa a decisão auditável.
- **O resumo do exemplo tem de carregar o campo que deve VARIAR.** O modelo copia
  o que vê, não o que a regra manda. Enquanto o resumo trazia só `componente`,
  `produto` e `planejamento[]` (fase, aulas, por_que), ele aprendeu o ritmo de
  aulas e não viu a variação de pontos — saía 3 em todas as aulas mesmo com o
  exemplo completo variando 3 a 6. Incluir `pontos` (contagem por aula) em cada
  item de `planejamento` do resumo é o que ensina a variação; a régua em prosa
  (`_ritmo_da_area`) ensina o ritmo. Faltando um dos dois, o comportamento
  correspondente não muda.
- **Dois exemplos por área, com ritmo diferente entre si — não três áreas com
  um exemplo cada.** Um exemplo por área ensina um ritmo só: o modelo copia o
  tamanho dele. O par contrastante da mesma área transforma a decisão em
  comparação ("parece com o menor ou com o maior?"), que é o raciocínio que se
  quer, e a mesma área comporta mais de um tamanho. O par não pode coincidir na
  contagem de construção do par (`tests/test_harness_sd.py` asserta `na != nb`).
  Todo exemplo novo passa antes pelos próprios validadores: teste de
  NÃO-falso-positivo, senão o padrão que o modelo copia reprova na hora de
  gerar.
- **Dois exemplos por área fazem o modelo CITAR os exemplos e convergir para o
  meio.** Medido: com o par no prompt, o `planejamento[].por_que` saiu com
  "ritmo equivalente ao exemplo de Sociologia ('Painel de fluxo…', 4 partes)" e
  todas as áreas ficaram com 3 aulas de construção — o 2 de Humanas
  desapareceu. Dois consertos, e os dois são necessários: mandar decidir pelo
  PROTÓTIPO (contar partes e etapas de montagem — cortar, unir, fixar, vedar,
  programar) e PROIBIR citar exemplo no texto (nem "como no exemplo", nem o
  nome, nem "ritmo equivalente ao exemplo X"): o exemplo é referência muda,
  nunca argumento.
- **Bloqueio é para invariante; preferência de forma vira aviso.** Regra que o
  modelo pequeno cumpre de forma instável (pontos iguais, passar do teto) não pode
  reprovar a SD: o professor fica SEM nada, que é pior que a SD imperfeita. No
  gate só entram 4 fases na ordem, teoria antes da construção e nunca cortada,
  1 aula de teste após, socialização por último e coerência produto ↔ partes ↔
  passos ↔ materiais. O resto vira `aviso_aulas` ou aviso impresso, dizendo o que
  o professor faz. Corolário: não prometer taxa de aprovação por amostra de 3 —
  medir a bateria inteira, porque a regra que parecia resolvida caiu de 2/3 para
  4/12 quando rodou tudo.
- **Especificidade: proibir as aberturas genéricas pelo nome.** Sem isso o
  modelo de Humanas abre passo com "Exposição dialogada sobre…", "Análise
  crítica de…". Listar as aberturas proibidas e dar um exemplo concreto de
  substituição (o que é mostrado, calculado ou perguntado) no próprio texto da
  regra.
- **Implementação multiarquivo vai por spec numerada ao OpenCode** (modelo
  barato) num worktree; o agente grande escreve a spec, revisa o diff e roda a
  suíte e as gerações reais. Ajuste pequeno depois da bateria (1–3 trechos) o
  agente faz direto, sem nova rodada.

Quando o protótipo não cabe nas aulas disponíveis: a construção encolhe; se
ainda não couber, a SD avisa o professor que ele precisa de mais aulas
disponíveis para aplicar no Maker — nunca corta a teoria.

## Exemplos: formato e verificação

Rascunhos em `/home/armando/labmaker/harness/exemplos/*.json` (fora do repo até
aprovação). Chaves: `componente`, `area`, `ano_serie`, `titulo`,
`produto_final{nome,tipo_artefato,descricao,partes}`, `planejamento[]`,
`metodologia[]{aula,titulo,fase,momento_3mp,passos,tabela_partes?,
pergunta_professor?}`, `materiais{no_maker,providenciar,trazer_de_casa}`.

Antes de mostrar ao Armando, conferir por código:
- todo `no_maker` existe em `lab.item` com `qtd_atual > 0`;
- todo `providenciar` está zerado no inventário (é o que justifica comprar);
- toda habilidade existe em `habilidades.codigo`;
- toda parte tem linha na tabela e todo material da tabela está na lista;
- aulas do planejamento == aulas da metodologia.

Realidade do armário que o exemplo tem de respeitar: quantidade de um item
limita o número de equipes (ex.: 4 sensores ultrassônicos → 4 equipes);
notebooks são usados um por equipe.

Entrega para revisão: um HTML com planejamento marcado "interno", a metodologia
como o professor lê, e um quadro com as perguntas de revisão pedagógica. Testar
no viewport de celular (tabela com `display:block; overflow-x:auto` e primeira
coluna com `min-width`, senão a palavra quebra no meio).

## O que copiar e o que não copiar de SD gerada por IA grande (Gemini)

Copiar: planejamento por fase antes do detalhe; pontos concretos; variação de
pontos que nasce do conteúdo; tabela de partes; encadeamento por entregas;
pergunta do professor na bancada; BNCC Computação dentro do passo.
Não copiar: material fora do inventário (parte da riqueza dela vem de ignorar o
armário), 50 min, rubrica dentro da SD.

## Bateria de aprovação

Testar o código do worktree com a imagem de produção, sem rebuild: montar o
`app/` do worktree por cima (`docker compose ... run --rm --no-deps -e
PYTHONPATH=/app -v <worktree>/app:/app/app:ro -v <script>:/tmp/r.py:ro -v
<saida>:/saida api python /tmp/r.py ...`). Script de bateria grava
`/saida/<tag>.json` + `.html` e imprime uma linha `RES {json}` por SD (fases,
pontos, tabelas, `por_que` da construção, aviso) — envolver cada geração em
`try/except` para uma SD quebrada não derrubar a bateria; rodar em background
com `notify`.

12 SDs (6 temas × 2 gerações; 2 Humanas, 2 Exatas, 2 Técnico) com o modelo de
produção. Medir por SD: aulas por fase, construção × componente, pontos por
aula, partes/materiais, avisos. Aprovar se a construção varia com o componente,
nenhuma corta a teoria, ≥10/12 sem aviso e os pontos citam concretos. Depois:
tabela + 1 HTML por área para o Armando → portões de publicação.

## Teto de tokens e modelo: dois gargalos diferentes

A comparação de modelo faz parte da bateria, não é opcional. Medido nos mesmos
temas:

| modelo | teto 8k | teto 24k |
|---|---|---|
| lite (flash-lite) | 4/12 sem aviso | 2/6 sem aviso |
| modelo de raciocínio | 0/6 — `content` null em todas | 6/6 sem aviso |

- **O teto explica o vazio, não a qualidade.** Subir de 8k para 24k não melhorou
o lite: ficou em ~1/3 nas duas rodadas. O harness dá o piso; modelo pequeno
continua caindo na grade de pontos iguais mesmo vendo três exemplos variando.
- **Modelo de raciocínio gasta o teto inteiro pensando.** Assinatura para
reconhecer: `finish_reason=length`, `usage.completion_tokens_details.
reasoning_tokens` igual a `completion_tokens`, `content` null. Conferir esses
três campos antes de acusar o prompt, e subir o teto para 24k — 12k não basta
esses modelos.
- **Se o de raciocínio acerta e o de produção não, o problema é o modelo.**
Nesse caso a recomendação ao Armando é troca de modelo com o custo na mesa,
não mais uma rodada de prompt.

## Modelo por tarefa (Plan/Act) — e o default que escala o custo

Cada tarefa tem variável própria; o default global é armadilha:

| tarefa | variável | modelo |
|---|---|---|
| SD (percurso, aulas) | `SD_MODEL` | raciocínio (`google/gemini-4-hydrogen`) |
| trilha anual | `TRILHA_MODEL` | barato (`google/gemini-3.5-flash-lite`) |
| DEP (relatório de atividade) | `DEP_MODEL` / `DEP_MODEL_FALLBACK` | barato / deepseek flash |
| teto de saída | `SD_MAX_TOKENS` | 24000 |

- **`OPENROUTER_MODEL` é default silencioso de quem não tem variável própria.**
  `trilha.py` já lia `TRILHA_MODEL`, mas a variável nunca foi criada: caía no
  `OPENROUTER_MODEL`, que é o modelo caro. Subir a SD para raciocínio escalou a
  trilha junto, sem erro, sem log e sem ninguém notar — o custo aparece só na
  fatura. Ao trocar o modelo de uma tarefa: `grep -rn 'getenv("[A-Z_]*MODEL'
  app/*.py llm.py`, criar a variável de CADA tarefa no `.env` e provar no
  container (`docker exec labmaker_api sh -c 'echo SD=$SD_MODEL;
  echo TRILHA=$TRILHA_MODEL; echo DEP=$DEP_MODEL'`).
- **O nome do modelo não se chuta.** `google/gemini-3.5-pro` devolveu
  `400 is not a valid model ID` em todas as gerações: consultar
  `/api/v1/models` e usar o id exato — família e apelido não bastam.

## Custo antes de rodar

Ele pergunta se o crédito dá antes de autorizar rodada longa. Calcular e
mostrar antes de gastar:

- saldo: endpoint `/api/v1/credits` da OpenRouter devolve `total_credits` e
  `total_usage`; saldo = diferença. A chave sai do `.env`, nunca digitada no
  comando nem impressa.
- preço: `/api/v1/models` traz `pricing.prompt` e `pricing.completion` em dólar
  por token, por modelo.
- estimativa por SD = `prompt_tokens × preço_entrada + completion_tokens ×
  preço_saída`.

Medido no modelo de raciocínio com 24k: **~US$ 0,117 por SD** (≈18k entrada +
12k saída), contra ~US$ 0,004 no lite. Reportar saldo, custo por SD, custo da
bateria e quantas SDs ainda cabem — e lembrar que o retry pode dobrar a conta.
