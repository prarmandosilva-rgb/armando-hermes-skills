---
name: labmaker-sd
description: "Gerar e auditar a SD do LabMaker (percurso e aulas)."
version: 1.1.0
author: Hermes Agent
license: MIT
tags: [labmaker, sd, pedagogia, 3mp, rubrica, prompt]
metadata:
  hermes:
    tags: [labmaker, sd, pedagogia, 3mp, rubrica, prompt]
    related_skills: [labmaker-artefato, maker-blueprint, vault-labmaker, labmaker-ops]
---

# Sequência didática do LabMaker — percurso, não lista de tarefas

## When to Use

- Vou gerar uma SD, mexer no `plano_system.txt`, nos validadores de geração ou no
  renderizador da SD.
- O professor (ou o Armando) reclamou que a SD "já começa no protótipo", que a
  aula tem um passo só, ou que a teoria desapareceu.
- Preciso julgar se uma SD está pronta para uso em sala.

> O contrato do **objeto construído** (tipo, nome, lista de peças) fica na skill
> `labmaker-artefato`. Aqui é o **percurso pedagógico** que leva até ele.

## Como conversar sobre mudança pedagógica (preferência do Armando)

Ele é pedagogo e gerente do projeto; quem traduz pedagogia em código é o agente.
Antes de mexer no prompt da SD:

1. **Devolver o entendimento na língua dele**, curto e em bullets, com as palavras
   que ele usa (problematização, organização do conhecimento, aplicação, percurso,
   atividade central). Sem código, sem schema. Fechar com "se é isso, confirma".
2. **Só depois o plano técnico**, explicitamente condicionado ao item 1.
3. Quando ele manda pesquisa/estudo de outra IA, **aproveitar o conceito e dizer o
   que não serve** — nunca encaixar à força. Exemplo recorrente: few-shot em
   Markdown não entra num pipeline que valida JSON; o exemplo entra como JSON.
4. Dizer em voz alta o que **não** será entregue antes de ele descobrir no
   resultado.
5. **Publicar é ato separado.** Ele aprova o formato vendo HTML, não lendo diff.
   Nada de `up -d` em etapa intermediária; os portões são "Aprovado" →
   "Aprovado push" → "Aprovado deploy".
6. **"Não mexa em nada ainda" = modo escuta.** Ele dita a ideia em áudios curtos,
   um por vez. A cada peça: devolver o entendimento em bullets, apontar o conflito
   com o que o código faz hoje, fazer no máximo 1–2 perguntas e esperar. Proposta
   consolidada só quando ele disser que terminou; implementação só depois de ele
   aprovar o plano (entregue como HTML, com as decisões que são dele numeradas).
7. **Quando ele reler e corrigir a própria avaliação, conferir os dados antes de
   concordar ou discordar** — e se o agente também errou a leitura, dizer.
8. **Custo importa — é padrão, não só quando ele pede, e é permanente.** Ele
   confirmou que quer a skill `caveman` sempre ligada nesta frente ("usa sempre
   a skill que ajuda a economizar token"): resposta curta é o default, sem
   esperar o pedido. Construção multiarquivo vai por spec ao OpenCode (modelo
   barato) em worktree; o agente grande fica com spec, revisão do diff, testes e
   leitura das gerações reais. A economia de token tem categoria própria no repo
   de skills — `custo/`: **`caveman`** (sempre ligada nesta frente; resposta curta
   é o default) e **`defuddle`** (extrai página web em Markdown limpo, corta
   menu/ruído ao ler documentação). Não há outra skill de custo; quando ele pedir
   "a skill de custo", dizer isso e aplicar as medidas, não inventar uma.
   O par técnico disso é **modelo por tarefa (Plan/Act)**: só a SD (percurso,
   raciocínio pedagógico) roda em modelo de raciocínio; trilha, DEP e resumos
   rodam no barato. Toda variável de tarefa tem de estar setada no `.env` — ver
   `references/pitfalls-operacionais.md` (o default global é armadilha de custo).

## Regra zero — a SD é o percurso; o artefato é o fim dele

A ordem não se inverte: o aluno **estranha** o problema → **entende** o conceito →
**constrói**. Se a SD começa no protótipo, o aluno monta sem saber por quê e o
professor perde o argumento para defender as aulas na escola.

Sintoma mais confiável de SD malformada (mais que campo faltando): a metodologia
encolhe para caber em volta do artefato e saem aulas com um passo só.

## Os Três Momentos Pedagógicos (Delizoicov, Angotti & Pernambuco)

| momento (`momento_3mp`) | o que acontece | onde costuma ficar |
|---|---|---|
| `problematizacao` | contexto real + pergunta norteadora + saberes prévios | primeiras aulas, sala |
| `organizacao` | professor sistematiza: lei, fórmula, resolução guiada | aulas do meio, sala |
| `aplicacao` | aluno usa o conceito no projeto: construir, testar, otimizar, socializar | aulas finais, laboratório |

Regras que o sistema tem de impor (não apenas pedir no prompt): a primeira aula
que usa material do laboratório não pode ser a aula 1; nenhuma aula de
`aplicacao` antes de as de `organizacao` entregarem o conceito; proporção mínima
de aulas de sala antes do maker. **Dar os campos não muda o comportamento** — com
`momento_3mp` obrigatório o modelo preencheu tudo certo e ainda assim distribuiu 1
aula de teoria para 3 de construção. Quem obriga é o validador.

## A base invariante — 4 fases fixas (decisão do Armando, 03/12/2026)

Toda SD, de qualquer componente, nasce com **quatro fases obrigatórias, sempre
presentes, sempre nesta ordem**:

| # | fase | momento 3MP |
|---|---|---|
| 1 | Problematização | Problematização inicial |
| 2 | Organização do conhecimento | Organização do conhecimento |
| 3 | Construção e teste | Aplicação do conhecimento |
| 4 | Socialização | Aplicação do conhecimento — **extensão** |

O 3MP tem só três momentos, por isso **a fase 4 estende a aplicação**: mesma
família, ato diferente (construir ≠ apresentar). Cada fase declara
`atividade_central`, as `competencias` (BNCC e BNCC Computação) que aquela
atividade mobiliza e suas `aulas`. **Nomes de fase são fixos**, não livres — é o
que evita a sopa de sinônimos que o modelo produz sozinho ("Organização conceitual
e planejamento", "Prototipagem") e permite validar a sequência comprimida de
`momento_3mp`, que é canonical e não depende do texto da fase.

**Quem decide o número de aulas é a IA**, derivando da base. O formulário não
pergunta "quantas aulas você quer": pergunta, no máximo, **quantas o professor tem
disponíveis**, e isso é **TETO**, não encomenda — `n_aulas` opcional (`None` =
dimensione pelas 4 fases), `ge=4`. No portal o campo é **"Aulas disponíveis",
marcado `opcional`, começando vazio**; o **`?` tem de dizer o que acontece nos dois
casos** (se preencher, é teto e o corte sai da construção; em branco, a IA usa o
tamanho que a base pedir). Um `?` que só repete o rótulo do campo não serve — o
professor precisa da consequência, não da definição.

O professor **pode aumentar** depois, nunca diminuir; na tela, porém, não existe
caminho para aumentar (decisão do Armando) — o bloco "Quantidade de aulas" saiu da
SD aberta e o professor lê o que a IA entregou. O endpoint `/api/sd/{id}/duracao`
segue aceitando aumento e recusando redução com 422 (`bloquear_reducao` em
`app/duracao.py`, regra de servidor, vale para SD já no ar). Sem teto não há
divergência, então a comparação com `duracao_sugerida` saiu de `_validar_plano`.

Duas armadilhas do teto:

- **`plano['n_aulas']` é o que a IA escreveu, não o teto** — gravar
  `len(plano["metodologia"])` (fallback no teto); herdar o pedido faz o cabeçalho
  mentir sobre o tamanho da SD.
- **A validação é de estrutura, não de duração**: `_validar_estrutura_aulas`
  recusa menos de 4 aulas. Passar do teto **não reprova** (harness v17): vira
  `plano["aviso_aulas"]`, impresso antes da Metodologia como "Aulas
  necessárias", dizendo ao professor quantas aulas o projeto pede — nunca
  misturar no `_aviso` BLOQUEANTE.

**Ordem garantida ≠ boa distribuição — e a resposta NÃO é número fixo.** Com a
base obedecida, uma SD de 6 aulas saiu 1/1/4; a correção tentada foi proporção
fixa 2/2/3/1 calculada no servidor (`distribuir_fases`, `_validar_proporcao`).
Direção aprovada pelo Armando depois: **problematização ~2, fundamentos ~2,
construção VARIÁVEL (decidida pela IA conforme componente e protótipo, com
justificativa), teste 1, socialização 1** — o total muda de SD para SD. Quando
não cabe no teto, a construção encolhe e a SD avisa o professor que precisa de
mais aulas; a teoria nunca é cortada. Como dar à IA o critério para decidir:
`references/harness.md`. Qualquer constante aplicada a toda SD (proporção, número
de pontos por posição) vira molde e foi recusada pelo Armando.

Especificação aprovada: `/home/armando/labmaker-worktrees/spec-sd-base.md`.

## Anatomia de uma aula (45 min, tempo oficial da escola)

Cada item de `metodologia`: `aula`, `titulo`, `fase`, `momento_3mp`,
`duracao_min` (sempre 45), `papel_professor`, `papel_aluno`,
`material_da_aula` e `passos`.

- **A quantidade de pontos sai do CONTEÚDO de cada aula — nem mínimo, nem faixa,
  nem fórmula, nem tabela.** Medido: com mínimo de 3 o modelo fixou 4 em todas as
  aulas (o banco inteiro só tinha 1–4, nunca 5 — o mínimo virou teto invisível);
  faixa em prosa regrediu a `4,4,4,4,4,4,4,4` no primeiro tema abstrato; tabela
  por posição ("aula 1 = 4") vira molde entre SDs; "1 ponto por peça + 2" conta
  peças em vez de pensar a aula. Para o Armando, 1 ou 2 pontos podem estar certos
  se o conteúdo for assim. A variação vem de: exemplos que variam por conteúdo,
  exigência de especificidade (cada ponto nomeia experimento, autor, número,
  pergunta ou material) e tabela de partes na aula de construção — ver
  `references/harness.md`. A única checagem de quantidade que reprova é "todas
  as aulas com o mesmo número" (`_validar_pontos_iguais`). Para auditar, medir
  antes a distribuição de todas as SDs do banco, não de uma só.
- **Nas aulas de construção, todo passo é manipulação física** (medir, cortar,
  lixar, colar, montar, prender, testar). "Discutir em grupo", "pesquisar na
  internet" e "assistir vídeo" são proibidos como passo central — sem essa
  proibição a aula maker vira aula expositiva com material na mesa.
- **Ciclo maker como raciocínio interno:** idear → construir → testar → otimizar,
  na ordem das aulas de construção (a primeira idea e começa a construir, a
  última testa e otimiza). É a justificativa de a construção ocupar mais de uma
  aula — e não aparece no documento.
- `papel_professor` / `papel_aluno` são o que transforma "atividade" em aula.
- `material_da_aula` vazio é legítimo nas aulas de sala; nas de laboratório tem de
  bater com a lista de materiais da SD.
- `etapa` (sensibilizacao/investigacao/prototipagem/teste/socializacao) é **campo
  legado**: opcional no prompt, não impresso, preservado só para SDs antigas.

Validações que rejeitam e devolvem ao modelo só cobram invariantes: fase
faltando/fora de ordem/fundida; fase sem atividade central ou sem competência do
catálogo; teoria cortada; material de laboratório antes da construção; momento
3MP trocado; incoerência produto ↔ partes ↔ passos ↔ materiais.

- **Aula 2 que organiza equipes é problematização válida**, não desvio — é o
  modelo do Armando. Julgar a aula pelo conjunto dos pontos, não por um termo
  ("notebooks do laboratório" sozinho não tira a aula da sala).
- **Notebooks: só 8 disponíveis** — um por equipe, nunca individual.

## Auditar a disposição de uma SD (quando o professor diz "a ordem está errada")

**Comparar posição por posição com a lista DELE, nunca com o formato de outra SD.**
Erro cometido e retratado: a SD foi acusada de inverter os blocos 2–4 porque as
primeiras aulas não pareciam com as do exemplo de Genética; lida lado a lado com a
lista do professor, os oito títulos batiam exatamente na mesma ordem. O exemplo
serve para julgar profundidade, nunca para julgar ordem de outra SD.

Procedimento:

```bash
docker exec labmaker_db psql -U admin -d labmaker_db -A -t -c "
SELECT a->>'aula' || ' | ' || (a->>'fase') || ' | ' || (a->>'titulo')
       || ' | passos=' || jsonb_array_length(a->'passos')
FROM planos_aula, jsonb_array_elements(plano_json->'metodologia') a
WHERE id=<id> ORDER BY (a->>'aula')::int;"
```

Coloque a saída em duas colunas com a lista do professor e olhe o que **de fato**
divergiu: título, posição, fase ou contagem de pontos. O sintoma "não variou" é de
contagem; "errou a ordem" só existe se a linha do professor e a do banco
discordarem na posição. Antes de acusar, medir a distribuição de todas as SDs do
banco (`string_agg(DISTINCT jsonb_array_length(...))`) — é isso que revela teto
invisível, e não uma SD isolada.

## Avaliação — pesos e rubrica convivem, em lugares diferentes

- `avaliacao[].peso` soma **exatamente 100**.
- `avaliacao[].rubrica` descreve **qualidade**: 4 dimensões × 4 níveis, descritor
  observável em cada célula. Dimensões de referência: **Fundamentos**,
  **Protótipo**, **Registro** e **Comunicação**. Descritor em uma frase de até
  ~12 palavras — texto longo em 16 células vira ilegível e infla a geração.
- **Na SD, nenhuma rubrica**: o documento mostra só *Instrumento | Peso |
  Critérios*.
- **Na seção `avaliacao`** (botão Avaliação em Minhas SDs) a rubrica entra e
  **substitui os critérios**: a tabela vira *Instrumento | Peso* e abaixo vem a
  rubrica. O professor avalia pelo que observa em cada nível.
- Implementação: `render_md(..., com_rubrica=False)` por padrão e
  `obter_secao_sd` passa `com_rubrica=(slug == "avaliacao")`. Rubrica é dado de
  seção, não de documento.

## Trilha de aprendizagem ≠ SD

A trilha é o **mapa do aluno** (marcos verificáveis por fase: compreender,
projetar, construir/testar, comunicar), em documento próprio. A SD é o **plano do
professor**. Não duplicar um dentro do outro.

## O artefato continua obrigatório

Os campos pedagógicos não substituem o contrato do objeto: a SD continua devendo
`produto_final` com `tipo_artefato`, `nome`, `partes` e lista de peças coerente.
Antes de publicar mudança de percurso, rodar também os validadores do artefato.

**`produto_final.partes` é o que impede a aula de montagem de virar um passo
só.** De 2 a 6 partes nomeadas (peça de verdade: "mastro", "contrapeso",
"mitocôndria"); cada uma tem de aparecer pelo nome na construção — "montar as
organelas" no plural não conta. A forma melhor (direção aprovada) é a **tabela
de partes** na aula de construção: Parte | Como representa | Material do
inventário. Contrato completo em `labmaker-artefato`.

## Formato do documento — o detalhamento é RESUMO, não ficha de aula

O professor lê, de cada aula, **título e pontos**:

```
### Aula 2 - Organização Conceitual e Projeto (45 min)
1. Exposição dialogada sobre torque e condições de equilíbrio.
2. Desenho do croqui definindo dimensões e pontos de reforço.
3. Seleção dos materiais conforme o inventário do laboratório.
```

- **Nada das 4 fases e do 3MP vai para o documento** — nem tabela-resumo por fase,
  nem atividade central, nem mapeamento competência↔fase. São raciocínio interno
  da IA. Do lado de competências só o que já existe no cabeçalho (BNCC e BNCC
  Computação).
- **Não repetir por aula** `fase`, `momento_3mp`, `papel_professor`,
  `papel_aluno`, `material_da_aula`.
- **Não imprimir rótulo de `etapa` ao lado da duração.** `### Aula 2 - Título (45
  min | Sensibilização)` contradizia a fase nova. Regra geral: quando um sistema
  de nomes substitui outro, o antigo sai do documento, do prompt e da lista de
  campos — manter "por compatibilidade" produz a contradição.
- Os pontos são o que distribui os 45 minutos: concretos, curtos, em ordem.

Antes de publicar mudança de formato, gerar o HTML e entregar ao Armando para
revisão. **Não publicar por etapas**: build e `up -d` uma vez, com o formato já
aprovado.

## Mudar o prompt sem quebrar o produto

Uma etapa por vez, teste real (geração de verdade) em cada uma, publicação só no
fim:

1. **Campos novos, sem mexer na ordem** — o modelo passa a registrar momento,
   papéis, material por aula e rubrica; nada exigido ainda.
2. **Ordem e proporção nos validadores** — etapa de maior risco.
3. **Apresentação no documento** — detalhamento enxuto e rubrica na seção.
4. **Exemplo (few-shot)** — a SD aprovada entra **como JSON exemplar**, nunca como
   Markdown pronto.

**Texto novo no `user_prompt` entra como variável, não como parêntese no meio da cadeia.**
O prompt do plano é uma concatenação implícita de literais; meter
`+ (f"…" if cond else "…")` entre dois literais quebra a sintaxe do arquivo inteiro e o
`import app.main` só denuncia com `SyntaxError: Perhaps you forgot a comma?` na linha
seguinte. Monte o trecho antes (`teto_txt = f"…" if cond else "…"`) e entre com
`+ teto_txt +`. E rode o import antes do teste real: erro de concatenação não aparece no
`pytest` de unidade que não importa o módulo.

### Exemplo (few-shot) — é o que dá profundidade

Regra dá o **piso** (o que é proibido); exemplo dá o **padrão de qualidade**:

> fraco — "exposição dialogada sobre equilíbrio estático"
> bom — "derivar P = mg a partir da Lei de Newton; calcular o peso da carga de
> cada equipe; resolver: se a carga está a 30 cm da base, qual é a força peso?"

- **O exemplo tem de ser de outro tema** — do mesmo assunto o modelo copia o
  conteúdo em vez da qualidade, e "copie a forma, nunca o conteúdo" sozinho não
  segura. O tema não se inventa: pesquisar o conteúdo real daquele bimestre/série
  no currículo (BNCC + currículo catarinense) e propor ao Armando antes de
  escrever. "Tema distante" é distante do que o professor pede, não do currículo.
- Canônico atual em produção: **Biologia, 1ª série EM — genética mendeliana**, em
  `app/prompts/exemplo_sd.json`, injetado por `_bloco_exemplo()` dentro do
  `_system_prompt()` — não no `plano_system.txt`, para o JSON ficar editável e
  validável. **Um exemplo só ensina um ritmo só**: com 3 aulas de construção
  nele, o modelo copia o 3. No harness v17 são **seis arquivos, dois por área**
  (`app/prompts/exemplos/{chs,cnt,tp}_{a,b}.json`), e o par da mesma área tem
  **ritmos de construção diferentes entre si** (CHS 2 e 3; CNT 3 e 4; TP 4 e 3):
  `_bloco_exemplo(area)` manda os DOIS da área completos e os outros em resumo, e
  `_ritmo_da_area` põe no user prompt os dois ritmos lado a lado — a pergunta
  passa a ser "meu protótipo parece com qual dos dois?", que é o raciocínio de
  professor, em vez de "copie o tamanho do exemplo". Sem a régua o modelo pequeno
  ignora a diferença; com um exemplo só não há com o que comparar. Teste que
  trava isso: o par de cada área tem de ter contagem de construção diferente.
  Ver `references/harness.md`.
- **Exemplo escrito com o inventário real** (`lab.item`, `qtd_atual > 0`), e
  conferido por código antes de mostrar. Exemplo com material inexistente ensina
  o modelo a inventar.
- **A instrução de cópia tem de dizer o que copiar** (profundidade, concretude,
  variação de pontos por conteúdo) — senão o modelo copia também a uniformidade.
- **Autoverificação no fim do prompt** (perguntas binárias: fases na ordem,
  teoria antes da construção, construção só com manipulação, cada ponto concreto,
  artefato nomeado e coerente, material citado existe na lista). Instrução em
  forma de checklist responde melhor que parágrafo no meio das regras.
- **Peça ideal que a escola não tem: use a mais próxima do inventário e sinalize
  com " ⚠️" no fim do nome.** Inventar material que não existe faz o professor
  descobrir no dia da aula.
- Mostrar **uma fase inteira com profundidade** — é a fase 2 que costuma sair rasa.
- Escrever, aprovar com o Armando, e só então colocar no prompt.

## Pitfalls (índice)

Detalhe e mecanismo: `references/pitfalls-operacionais.md`. Os que mais custam
tempo:

- **Reconstruir a imagem antes de julgar o prompt** — `run` usa a imagem já
  construída; sem `build api` o teste roda contra o prompt velho, e `build` não
  publica (só `up -d api`).
- **Validador novo precisa de prova de NÃO-falso-positivo** — gerar SD real com e
  sem teto e confirmar `_aviso` vazio; teste unitário só prova a rejeição.
- **Regra nova (ou removida) quebra testes do comportamento antigo** — ajustar no
  mesmo commit, com docstring do contrato que vale agora.
- **Teto de tokens vale em TODOS os caminhos de chamada** — corrigir `gerar()` não
  conserta `gerar_json()` (wrappers separados, o segundo ficou devolvendo `None`).
  Modelo de raciocínio gasta o teto inteiro em `reasoning_tokens` e devolve
  `content` null com `finish_reason=length`; o wrapper tem de levantar erro
  citando `finish_reason`/`reasoning_tokens` em vez de deixar o chamador quebrar
  com `'NoneType' object has no attribute 'strip'`.
- **Palavra de medida comum não pode ser gatilho de validador de conceito.**
  `massa` estava na lista que exigia carga e contrapeso, e toda SD de osmose —
  que mede a massa do saco — saía com aviso falso de lista incompleta. Separe os
  gatilhos: carga/contrapeso só para força, torque, peso e equilíbrio; instrumento
  para qualquer promessa de medição. Regra geral: quando o gatilho é também um
  substantivo de medida (massa, volume, tempo), ele pertence à checagem de
  instrumento, nunca à de peça.
- **Validador novo entra com teste de falso positivo, não só de rejeição** — e o
  teste antigo que codificava o gatilho removido é ajustado no mesmo commit,
  dizendo no docstring qual contrato vale agora.
- **Antes de culpar o modelo por material ausente, consultar o estoque.** O prompt
  só vê `lab.item` com `qtd_atual > 0`; com cola, fita, barbante e isopor zerados,
  o aviso "falta material de união" é dado real, não erro de geração. Item zerado
  e necessário vai em `providenciar` (ou `trazer_de_casa`):
  `SELECT nome, qtd_atual FROM lab.item WHERE nome ~* '(cola|fita|adesiv|...)'`.
- **Vocabulário do validador vem do inventário real.** Aviso bloqueante contra
  lista correta ("Adesivo plástico para PVC" não contava como união, "Chumbada"
  não contava como carga) — ao ver aviso, ler a lista gravada da SD antes de
  mexer no prompt; muitas vezes o erro é do validador.
- **Aviso numa SD do professor: separar falso positivo de problema real**,
  item por item, e dizer quais eram erro do sistema.
- **Bateria sem comparação de modelo culpa o harness errado.** Rodar os mesmos
  temas no modelo de produção E num modelo de raciocínio (teto 24k) antes de
  mexer no prompt outra vez. Medido: lite ~1/3 sem aviso em qualquer teto (4/12
  com 8k, 2/6 com 24k), raciocínio 6/6 com 24k e 0/6 com 8k (todas `content`
  null). O harness dá o piso; não compensa modelo pequeno. Se o de raciocínio
  acerta e o de produção não, a recomendação é troca de modelo com o custo na
  mesa, não mais uma rodada de prompt.
- **Rodada longa: calcular saldo e custo antes de começar.** Ele pergunta se o
  crédito dá antes de autorizar, e a chave não entra no comando nem é impressa.
  Saldo pelo endpoint `/api/v1/credits` (total_credits − total_usage), preço por
  `/api/v1/models` (`pricing.prompt`/`pricing.completion`), custo por SD =
  tokens × preço. Medido com 24k: ~US$ 0,117 por SD contra ~US$ 0,004 no lite —
  ~30× mais caro para 3× mais acerto. Reportar saldo, custo da bateria e quantas
  SDs ainda cabem, lembrando que o retry pode dobrar a conta.

## Referência

- Harness (planejamento, estrutura, especificidade, tabela de partes, exemplos por
  área, bateria de aprovação): `references/harness.md`.
- Modelo pedagógico completo (fases, exemplo aula a aula, marcos da trilha,
  rubrica, costura com a trilha anual): `references/modelo-pedagogico.md`.
- Pitfalls de geração/auditoria/deploy, um por mecanismo:
  `references/pitfalls-operacionais.md`.
- Especificação aprovada do contrato: `/home/armando/labmaker-worktrees/spec-sd-base.md`.
