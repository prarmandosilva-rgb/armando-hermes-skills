# Trilha de Aprendizagem — o documento do laboratório

Dois documentos, dois momentos. Confundir os dois faz o plano resolver o problema errado.

| Documento | Momento | Escopo |
|---|---|---|
| **SD** (`plano_json`, render NTE) | sala de aula | N aulas de teoria, habilidades BNCC, metodologia, DUA, referências |
| **Trilha de Aprendizagem** | laboratório Maker | **1–2 encontros** de prototipagem ("mão na massa") |

A Trilha **substitui a Ficha de Frequência** e é **documento próprio** (rota
`GET /sd/{id}/trilha/documento`, impresso pela aba Trilha do portal): uma página por
equipe, sem tabela de chamada. O documento de Materiais de Apoio fica só com os desenhos
(Componentes da Equipe e Kit de Hardware).

## Estrutura (decidida pelo Armando, validada na SD 982 com 2 equipes)

**Uma trilha por SD, N impressões.** Todas as equipes fazem o MESMO projeto e passam
pelas MESMAS etapas — o que muda entre elas é só o número e os nomes dos alunos. Então
o gerador roda **uma vez** (uma chamada de IA) e o render imprime **uma página por
equipe**, com etapa completa em cada página. Nunca gerar trilha por equipe: seria
duplicar custo e divergir texto.

```
Trilha de Aprendizagem
Turma: <turma>            (só quando o contexto informa)
Laboratório: Laboratório Maker
Áreas do conhecimento: <área do componente>
Ano/Série: <série> - Aulas: <n_aulas da SD>
Componente: <componente>

Tema: <titulo da SD>

--- página da equipe (repete por equipe) ---
Equipe N
  Alunos da equipe: <nomes do roster; sem roster, linhas em branco>
  Etapa 1 — <papel da RA>
    <responsabilidades da RA, sem reescrever>
    <pergunta principal>
    <o que a equipe faz>
    Entregam: <recurso> (+ link do CSV quando planilha)
    Alunos nesta função: <nomes escolhidos no clique; sem escolha, traço para preencher>
  Etapa 2 — <próximo papel>
  ...
  Etapa de quem testa: + Checklist de funcionamento e segurança (☐ por item)
```

Regras que não mudam:

- **Número de etapas = número de papéis da RA**, repetidas em cada página de equipe. A RA
  (`dep.dep_json->'equipes'`) já traz papéis e 3 responsabilidades cada — não inventar
  etapa nem fundir papel.
- **O checklist vive DENTRO da etapa de quem testa** (papel/`recurso.formato` que fala de
  teste, qualidade, verificação), não como bloco separado: todo componente tem alguém
  conferindo se funciona.
- **Nomes de aluno vêm do roster**, não do prompt: `plano_json["equipes"]` → lista de
  alunos por equipe. Sem roster, uma página "Equipe ____" com linhas em branco — nunca
  nome fictício.
- **"Alunos nesta função" se distribui por CLIQUE com alvo, como na aba Equipes.** O topo da
  página da equipe é o **pool** — "Alunos da equipe" com quem ainda não tem função. Abaixo dele,
  os botões **Etapa 1…N** escolhem o alvo (ativo destacado) e a caixa da etapa escolhida mostra
  quem já está nela. Clicar no nome do pool **tira o nome de lá** e o coloca na etapa ativa;
  clicar no nome dentro da etapa devolve ao pool. Um aluno ocupa **uma** função por equipe.
  Modelos descartados, todos com a mesma leitura errada ("a equipe toda está nesta função"):
  quadrinho ☐, chip com o nome, e a lista completa em cada etapa com o escolhido só destacado.
  O que vai para o papel é **só quem foi escolhido** (`@media print` esconde pool, seletor de
  etapa e avisos de vazio); se ninguém foi escolhido, traço em branco. O sistema continua sem
  inferir vínculo aluno↔papel — quem decide é o professor, e a decisão fica gravada.
  O escolhido não se repete em parágrafo acima da lista: duplica a leitura na mesma etapa.
- **Vocabulário do componente.** Biologia fala de ciclos/eutrofização, Física de
  energia/movimento, Geografia de distribuição espacial. Trilha neutra não é reconhecida
  pelo professor como a aula dele.
- **Recurso com cabeçalho explícito.** Planilha de coleta sai com colunas nomeadas e
  **download em CSV gerado pelo sistema** (`GET /sd/{id}/trilha/csv/{i}`: cabeçalho + uma
  linha em branco por aluno da equipe, `;` e BOM para abrir no Excel/Sheets sem ajuste).
  Decisão do Armando: CSV, não link de Drive/Sheets — permissão de conta institucional é
  assunto à parte.
- **Pergunta principal é gerada, uma por etapa**, derivada das responsabilidades daquele
  papel — não do tema em geral.
- **A Ficha de Frequência sai por completo**, sem documento paralelo: a chamada é feita na
  planilha online da SED e o professor não marca duas vezes.

## Contrato implementado (branch `f7-trilha`)

- Prompt: `app/prompts/trilha_system.txt` (`trilha_system v1`) — entrada = SD enxuta +
  papéis/responsabilidades da RA; saída JSON `{etapas:[{papel, pergunta_principal,
  o_que_fazem, recurso:{nome, formato, colunas}}]}`, `formato` ∈ `csv|documento|maquete|
  digital|teste`.
- Gerador: `app/trilha.py` — `validar()` recusa nº de etapas diferente do nº de papéis,
  papel fora de ordem, pergunta sem `?`, `o_que_fazem` < 40 chars, `csv` com menos de 2
  colunas; `gerar()` tenta 2× e grava `_prompt_version`.
- Rotas: `POST /sd/{id}/trilha` (única que consome cota; 404 sem RA), `GET /sd/{id}/trilha`
  (404 enquanto não gerada), `GET /sd/{id}/trilha/csv/{i}` (400 se o recurso não é planilha).
- Atribuições: `PUT /sd/{id}/trilha/atribuicoes` grava
  `plano_json["trilha_atribuicoes"] = {"<índice da etapa>": {"<nome da equipe>": ["Aluno", …]}}`.
  O clique no nome faz auto-save (~400 ms) e o render lê a mesma chave para destacar o que já
  estava escolhido — sem isso a marcação some no primeiro recarregamento. Chave por etapa **e**
  por equipe: a trilha é uma só, impressa N vezes, e cada equipe pode dividir as funções de um
  jeito. A rota valida dono do plano e descarta índice não numérico em vez de recusar o lote.
- Render: `render_trilha_html(dep, plano, ctx)` em documento próprio, `_corpo_trilha` como
  corpo; a trilha **não** é mais entrada de `_MATERIAIS_BLOCOS`. Sem trilha gravada, a rota
  responde 404 com orientação e o apoio continua imprimindo normalmente. O `TRILHA_CSS`
  precisa ser somado ao `css_extra` do `_html_wrap` **deste** documento — constante definida
e não injetada deixa as caixas sem espaçamento e os nomes saem grudados ("ANABEATRIZ"),
  o que parece erro de marcação.

**Pitfall de casamento:** `_equipes_ordenadas(dep)` ordena por **arquetipo/papel** (ordem
não igual à da RA), enquanto o modelo devolve as etapas na ordem da RA. Casar etapa por
**nome do papel**, nunca por índice — por índice, a página "Equipe 3" sai com a pergunta
de outro papel. E `plano_json` de SDs antigas pode ter `componente: null`: o cabeçalho
imprime "—" e isso é dado ausente na SD, não bug de render.

## Geração: híbrido, e por isso não é "skill" nem "subagente"

Código faz o determinístico (nº de encontros, equipes, alunos, componentes, validação de
schema, cache, versão do prompt); o prompt faz o julgamento pedagógico (por que esta rota,
que conceito pratica, como avaliar). Terceiro prompt versionado, no padrão de
`prompts/plano_system.txt` e `prompts/dep_system.txt`, com schema validado e teste.
Resultado gravado no `plano_json` com a versão do prompt — não regerar a cada abertura
(cota).

## BNCC Computação (base do "pensamento computacional")

3 eixos — **Pensamento Computacional**, **Mundo Digital**, **Cultura Digital** — e 26
habilidades **EM13CO01–EM13CO26** em 7 competências específicas (Resolução CNE/CEB nº
1/2022). Já populadas em `habilidades` com `etapa='EM'`, `componente='CO'`, `competencia`
1–7, `eixo`, `fonte` e `embedding` (seed idempotente em `scripts/seed_bncc_computacao.py`).

**Estar no banco não basta: habilidade transversal não entra na recuperação do componente.**
O catálogo é filtrado por área/componente, então `componente='CO'` nunca aparecia para
Física ou Biologia — 260 linhas de habilidades jamais geraram uma citação de computação. A
solução que funciona é **bloco próprio** no `load_rag_context`, agrupado por eixo, com
instrução de citar 2–3 que o projeto realmente desenvolve. A prova é uma SD gerada com
`grep -o 'EM13CO[0-9]*'`; ausência em tema não aderente é acerto, não falha.

**Texto oficial, sem scrape frágil:** a página de listagem (profez) trunca em ~15 itens e
muda de formato entre requisições. Use a página individual
`https://bncc.dev/habilidade/EM13CO<nn>` e leia o campo JSON `"texto": "..."` — vem
conferido contra o anexo do Parecer CNE/CEB 2/2022. Cinco URLs por chamada de
`web_extract`.

A SD passa a ter uma **seção própria "BNCC Computação"** com os três eixos explícitos e as
habilidades escolhidas — não basta aparecer misturada na seção Habilidades do componente. A
ordem de precedência é modelo (com justificativa do que o projeto mobiliza) → o que foi citado
dentro dos componentes → preenchimento do catálogo por afinidade; detalhe e armadilhas na
SKILL.md, seção "Catálogo de habilidades e BNCC Computação".
