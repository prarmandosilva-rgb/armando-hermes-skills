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
- Se o funcionamento cita um elemento (bandeja, funil, escala), esse elemento
  **tem** de aparecer na lista de peças e no desenho.

## Desenho isométrico — estilo manual de montagem

**Vista explodida (página 1)**

- Projeção isométrica: três eixos a 30° da horizontal; arestas verticais retas.
- Peças alinhadas no **eixo de montagem**, separadas ao longo de uma linha de
  centro tracejada — a ordem do desenho é a ordem de montagem.
- Cada peça com **balão numerado** e **linha de chamada** até a legenda (nada
  de número solto ao lado).
- **Setas de fixação** entre as peças que se unem (parafuso, cola, encaixe),
  apontando no sentido do encaixe.
- Arestas ocultas em tracejado; arestas visíveis em traço cheio.
- Sem gradiente, sem sombra, sem perspectiva cônica. Cor chapada, uma cor por
  família de material (MDF, PVC, metal, fixação).
- Cotas com linha de medida e setas nas duas pontas; texto sempre legível no
  papel A4 (nunca menor que 9 pt).

**Vista de funcionamento (página 2)**

- Corte do artefato mostrando o que acontece **dentro**: fluido, nível inicial
  (tracejado), nível final (cheio), amostra na posição real.
- Setas do percurso do material, numeradas na ordem do funcionamento.
- A grandeza medida escrita na própria vista (ΔV, m, d = m/V), não só na prosa.
- Quadro "o que mede" e "o que NÃO mede" ao lado — o limite é parte do desenho.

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
