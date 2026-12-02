---
name: maker-blueprint
description: "Draw and audit LabMaker build sheets to technical standard."
version: 1.0.0
author: Hermes Agent
license: MIT
tags: [labmaker, desenho-tecnico, isometrico, prancha, ensino-medio]
metadata:
  hermes:
    tags: [labmaker, desenho-tecnico, isometrico, prancha, ensino-medio]
    related_skills: [prancha-maker, vault-labmaker, labmaker-ops]
---

# Desenho técnico do Maker — regra rígida para Ensino Médio

## When to Use

- Vou desenhar, revisar ou aprovar qualquer prancha/vista de montagem do LabMaker.
- Alguém pediu "o desenho" de um artefato, protótipo ou dispositivo da SD.
- Uma prancha já existe e preciso decidir se ela serve para o aluno.

## Regra zero — o desenho responde perguntas, não enfeita

Uma prancha só é aprovada quando um aluno de 15 anos, olhando sozinho, consegue
responder: **o que é esta peça, de que material, onde ela vai, como se fixa, e o
que acontece quando o artefato funciona.** Se qualquer resposta for "não dá para
saber", o desenho está reprovado — por bonito que esteja.

## Ordem obrigatória

1. **Definir** o artefato e o mecanismo de medição (skill `prancha-maker`).
2. **Conferir a física** antes de desenhar (checklist abaixo).
3. **Conferir os materiais** contra a lista da etapa/trilha.
4. **Desenhar** em isométrico, vista explodida + vista de funcionamento.
5. **Validar visualmente** (Chromium + modelo de visão) com o checklist do aluno.
6. Só então entregar.

Nunca inverter: desenho bonito de artefato fisicamente impossível é o pior
resultado possível, porque parece certo.

## Checklist de física — reprovar sem exceção

| erro no desenho | por que é impossível | correção |
|---|---|---|
| tubo em pé sem fundo fechado | a água escorre | tampa, cap de PVC ou fundo colado — e a peça entra na lista |
| água contida em peça aberta na lateral | não há contenção | recipiente vedado, ou o método muda |
| peça "flutuando" sem apoio | não há gravidade zero | toda peça tem apoio, encaixe ou fixação desenhada |
| "régua" em cima de um bloco, sem fixação | régua não se sustenta em pé | régua colada/parafusada na lateral do tubo |
| duas chapas chatas chamadas de "L" | chapa reta não é cantoneira | desenhar o L de verdade ou renomear a peça |
| parafuso atravessando 3 mm de MDF sem porca | não fixa | parafuso + porca, ou cola quente, ou abraçadeira |
| tubo atravessando chapa sem furo | não há como passar | indicar o furo e o diâmetro |
| peça apoiada em aresta | tomba | base com dois apoios ou batente |
| estrutura de MDF 3 mm sustentando peso | flexiona | chapa mais grossa, ou reforço em L |
| seta de "fluxo" fora do artefato | não indica caminho | seta dentro do percurso, do que entra ao que sai |

Regra: **toda peça precisa de uma razão física para ficar onde está.** Se a
razão não está desenhada, ela não existe.

## Correspondência exata com a trilha

- A prancha usa **somente** materiais que estão na lista da etapa (SD/trilha).
- Cada peça desenhada tem **nome idêntico** ao da lista — nada de sinônimo
  criado no desenho.
- Peça que o mecanismo exige e a lista não tem → **bloquear** e devolver:
  "falta X para o artefato funcionar". Não inventar substituto silencioso.
- Quantidade e medida vêm da lista; quando a lista não traz medida, o desenho
  escreve "a definir pela equipe" em vez de número inventado.
- **Sem base declarada, usar a chapa padrão do inventário** (MDF 3 mm 30 × 50 cm)
  e chamar a peça de "Bancada de apoio". Nunca "placa sintética" nem material
  que não existe na prateleira: o professor reconhece o inventário e estranha o
  que não está lá.
- Se o funcionamento cita um elemento (bandeja, funil, escala), esse elemento
  **tem** de aparecer na lista de peças e no desenho.

## Definição do artefato — o tipo manda no desenho

Antes de montar a cena, o pipeline define **o que** o aluno constrói
(`app/prancha/definicao.py`). Isso não é etapa decorativa: é o que escolhe a
página 2.

> **Contrato do tipo** (`recipiente` | `eletronico` | `estrutura`), o que cada
> um obriga, hierarquia de leitura, regra 13 do prompt e receita de auditoria:
> skill **`labmaker-artefato`**. Aqui fica só o que o desenho faz com o tipo.

A definição devolve também `o_que_mede` (grandeza e unidade, ou
"comparação (sem grandeza numérica)"), `componentes` com papel
(sensor|controlador|leitura|estrutura|recipiente) e `fixacoes` com onde
(base|lateral|tampa|tubo) e como (parafuso|cola|encaixe|abraçadeira). É essa
lista que impede peça flutuante: sem `fixacoes`, o desenho não é aprovado.

- **Hierarquia e ambiguidade** — o tipo declarado pela SD vence tudo; SD sem o
  campo cai no texto e depois nos materiais; tipo ambíguo bloqueia a prancha.
  Ordem exata e como auditar: skill `labmaker-artefato`.
- **Validador determinístico de frases proibidas** ("tempo de queda", "calor no
tato", "tátil", "a gravidade separa", "a queda classifica"): bloqueia a
definição antes de virar desenho, porque texto plausível de mecanismo
inexistente passa por qualquer revisão humana apressada.
- **A heurística de reserva acerta o tipo e perde o porquê.** Se a chamada ao
modelo falha, a classificação cai em palavra-chave sobre os materiais (arduino/
sensor → eletronico; tubo/cano/pvc → recipiente; resto → estrutura). O desenho
sai estruturalmente correto e didaticamente vazio — foi assim que uma SD virou
"caixa genérica de MDF". Tratar esse resultado como provisório e dizer ao
professor, em vez de apresentar como definitivo.
- Custo: com a validação visual ligada são **duas** chamadas de IA por prancha
(definição + auditoria), o que explica a espera de 10–20 s por clique.

## Desenho isométrico — estilo manual de montagem

**Vista explodida (página 1)**

- Projeção isométrica: três eixos a 30° da horizontal; arestas verticais retas.
- Peças alinhadas no **eixo de montagem**, separadas ao longo de uma linha de
  centro tracejada — a ordem do desenho é a ordem de montagem.
- Cada peça com **balão numerado** e **linha de chamada** até a legenda (nada
  de número solto ao lado).
- **Fixação marcada na junta**, não com seta atravessando o vão: traço curto na
  emenda + rótulo com halo branco (`parafuso`, `encaixe`, `cola`). Seta que cruza
  um vão de explosão lê-se como objeto solto no vazio; quando as peças ficam
  longe uma da outra, a fixação vai só na legenda ("fixação: parafuso").
- Arestas ocultas em tracejado; arestas visíveis em traço cheio.
- Sem gradiente, sem sombra, sem perspectiva cônica. Cor chapada, uma cor por
  família de material (MDF, PVC, metal, fixação).
- Cotas com linha de medida e setas nas duas pontas, ancoradas na **aresta da
  frente** da peça (a aresta de trás cai no meio da placa e a cota parece
  flutuar sobre ela); decimal com vírgula; texto legível no papel A4 (nunca
  menor que 9 pt).
- Rodapé com **"Página 1 de 2" / "Página 2 de 2"**; à esquerda, só o título.
- **Artefato eletrônico não se explode.** Página 1 vira vista montada: componentes
  em fila **dentro** da área da base (com margem das bordas), parafusos desenhados
  sobre cada peça e o recipiente de amostra ao lado do sensor — **quem mede fica
  encostado no que é medido**. Explodir eletrônica espalha caixas soltas no ar e
  o aluno perde a montagem.

**Vista de funcionamento (página 2)**

- **Só existe corte quando existe recipiente.** SD sem tubo/caixa que segure
  líquido recebe a **vista montada** (peças na posição real, sem explosão) +
  os passos reais da RA. Corte genérico inventa um artefato que a SD não pede.
- **Artefato eletrônico tem página 2 própria: esquema de ligação em vista
  superior, estilo Fritzing**, com os moldes vetoriais reais dos componentes
  encaixados na protoboard, numeração discreta + legenda de peças e fios em
  Bézier coloridos (vermelho +5V, preto GND, uma cor por sinal) com legenda de
  cores. Rodapé com a atribuição CC-BY-SA dos moldes. Receita, armadilhas de
  renderização e cache: `references/fritzing-moldes.md`.
- **Sem molde disponível para o componente**, cair na cadeia em caixas
  **Sensor → Controlador → Leitura → Registro** com setas e o papel de cada uma
  embaixo. É o plano B, não o padrão.
- Nos dois casos: **nada de ΔV, níveis ou tampão** — esses elementos pertencem ao
  corte de recipiente e, aqui, inventam um artefato que a SD não pede.
- Na vista montada, a **tampa sai em contorno tracejado** (cutaway): caixa
  fechada esconde o interior e o aluno não vê onde os componentes ficam.
- Corte do artefato mostrando o que acontece **dentro**: fluido, nível inicial
  (tracejado), nível final (cheio), amostra na posição real.
- Setas do percurso do material, numeradas na ordem do funcionamento.
- A grandeza medida escrita na própria vista (ΔV, m, d = m/V), não só na prosa.
- Quadro "o que mede" e "o que NÃO mede" ao lado — o limite é parte do desenho.

Detalhe de implementação do renderer (projeção, oclusão, balões, cotas, corte):
ver `references/svg-renderer.md`. Regra que não se negocia: **as faces de todas
as peças são ordenadas por profundidade antes de pintar** — pintar peça por peça
faz a placa de trás cobrir a da frente quando elas se sobrepõem na explodida.

## Teste das dez perguntas do aluno

Antes de aprovar, responda olhando **só o desenho**:

1. Que peça é esta aqui no topo?
2. De que material ela é?
3. Como ela se fixa no resto?
4. Isto fica em pé ou deitado?
5. Por onde entra o material/água?
6. Onde eu leio o resultado?
7. A régua está presa onde?
8. Quantas peças iguais eu preciso cortar?
9. Qual é a ordem de montagem?
10. O que acontece depois que eu coloco a amostra?

Uma resposta "não sei" = reprovado, volta para o desenho.

## Validação visual automática

Renderizar o SVG no Chromium (Playwright, A4 paisagem, 2× DPI) e enviar a
imagem a um modelo de visão com o checklist acima. O modelo **não** aprova por
estética: ele responde pergunta por pergunta e aponta a coordenada do problema.
Reprovação volta ao gerador com a lista de defeitos, no máximo 2 tentativas;
na terceira, o artefato é devolvido para definição — não se insiste no desenho.

O validador **falha aberto**: rede, chave ou Chromium indisponível não bloqueiam a
prancha (só `aprovado: false` bloqueia). Receita completa — descoberta do modelo
de visão no catálogo, formato do JSON e como ler o veredito — em
`references/validacao-visual.md`.

## Moldes e ícones reais (Fritzing + assets maker)

**Eletrônica (página 2, vista superior).** Usar os SVGs do repositório
`fritzing/fritzing-parts` (`svg/core/breadboard`), licença **CC-BY-SA 3.0** — a
atribuição no rodapé é obrigatória. Arquivos em `app/prancha/moldes/`
(arduino_uno, protoboard, lm35, hc_sr04, lcd16x2), otimizados com
`svgo --multipass --precision=1`.

- **Pino exato**: as frações (x, y) de cada conector saem do próprio SVG —
  elemento `id="connectorNpin"` + nome no `.fzp`. Nunca estimar a posição do
  pino a olho: fio saindo do lugar errado é erro que o aluno percebe.
- **`svgo` remove o `viewBox`** quando ele é redundante com `width`/`height`:
  sem tratar isso o molde é escalado errado e vaza da folha.
- **`xlink:href`** nos gradientes do Fritzing: sem o namespace declarado, o
  Chromium aborta a página inteira.
- Cache obrigatório por componente (`lru_cache`) — os moldes somam ~180 KB.

**Materiais maker (página 1, legenda).** `app/prancha/assets/maker/` tem cano
PVC (com bolsa, joelho e cap), garrafa PET translúcida, latinha e tampinha
estriada, todos com gradiente. Aparecem como ícone de 20 px ao lado do nome na
lista de materiais — o aluno reconhece o objeto na bancada.

## Entrega no portal do professor

- **Nunca fixar o número da etapa que constrói.** Derivar da RA: varrer títulos e
  descrições dos passos (e, no formato antigo, o papel das equipes) atrás de
  montagem/montar/construção/protótipo/fabricação/execução; sem pista, usar a
  última etapa. Etapa fixa abre a prancha errada em toda SD que não tem cinco
  etapas na mesma ordem.
- O botão do portal só aparece quando a flag está ligada — consultar o status no
  backend em vez de esconder no CSS, senão a flag desligada deixa botão morto.
- Publicação, verificação e rollback: `references/deploy-portal.md`.

## Pitfalls (todos já aconteceram de verdade)

- **Pilha não é montagem.** Empilhar peças no eixo vertical sem encaixe
  desenhado produz "um T em cima de uma régua" — o aluno não entende nada.
- **Texto plausível esconde mecanismo inexistente.** "A gravidade separa por
  densidade" passou por três revisões. Só o bloqueio determinístico pegou.
- **Escala duplicada confunde.** Uma régua só, colada no tubo; o corte usa a
  mesma.
- **A IA varia entre rodadas.** Fixe no validador o que importa (peças,
  passos, cotas), não no prompt.
- **Desenho esquemático não é projeto executivo.** Não prometer geometria
  exata: dizer no rodapé o que o desenho garante.
- **Acento some nos nomes de peça** se o prompt não der exemplo literal
  ("Tubulação de PVC", "Painéis laterais").
- **Rótulo cortado é defeito, não economia.** `texto[:22]` produz "Sensor de
  Distância Ul" e o validador reprova; quebrar em duas linhas com
  `textwrap.wrap(t, 20)[:2]`.
- **Fixação escrita sem fixador desenhado não vale.** Escrever "fixado com
  parafuso" e não desenhar cabeça, haste e linha de chamada é reprovado: o aluno
  precisa ver onde a peça se prende.
- **Um desenho por componente distinto.** Repetir o mesmo item da lista (quatro
  placas iguais) não mostra a montagem; escolher um de cada papel.
- **Molde vetorial de terceiro quebra a página inteira quando o namespace falta.**
  SVG importado com `xlink:href` sem `xmlns:xlink` no documento faz o Chromium
  abortar a renderização — a imagem sai como página de erro, não como desenho.
  Ver `references/fritzing-moldes.md` antes de embutir qualquer SVG externo.
