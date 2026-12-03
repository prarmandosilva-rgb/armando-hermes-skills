---
name: prancha-maker
description: "Design and check LabMaker build sheets (prancha)."
version: 1.0.0
author: Hermes Agent
license: MIT
tags: [labmaker, maker, prancha, fisica, quimica, artefato]
metadata:
  hermes:
    tags: [labmaker, maker, prancha, fisica, quimica, artefato]
    related_skills: [maker-blueprint, vault-labmaker, labmaker-ops]
---

# Prancha do Maker — artefato, funcionamento e desenho

## When to Use

- Vou gerar a prancha de montagem de uma etapa da RA (etapa que constrói).
- Vou avaliar se o artefato proposto pela IA mede mesmo o que promete.
- Alguém pediu o "desenho" de um protótipo do laboratório.

## A regra que nasceu de um erro real

A primeira prancha gerada (SD 992, etapa 5) dizia que a amostra caía pelo tubo e
"a gravidade separava por densidade". Texto plausível, mecanismo inexistente —
nenhum aluno aprenderia nada e a professora não validaria. **O desenho não pode
nunca vir antes da definição do artefato.**

Ordem obrigatória: **definir → bloquear se inválido → desenhar**.

## Passo 1 — definir o artefato (nunca pular)

`~/labmaker/prancha/definir_artefato.py <plano_id> <indice_etapa>`

A IA assume o papel de professor de Química/Física e devolve: nome, princípio,
grandeza medida, 3–5 passos de funcionamento, teste de viabilidade, limitação e
material faltante. **Mostrar o texto ao Armando antes de desenhar.**

## Passo 2 — o bloqueio (regra dura, não sugestão)

Reprovar a definição, sem exceção, quando:

- o mecanismo for **tempo de queda / velocidade de queda** como medida de
densidade — depende da forma e do tamanho do corpo, não do material;
- a medida for **sensação tátil** ("calor no tato", "sente-se mais quente");
- aparecer "a gravidade separa", "a queda classifica" ou equivalente;
- faltar a **grandeza e a unidade** medidas;
- o passo de leitura não disser **onde** o aluno lê o valor (escala, nível,
  visor) nem **como** a escala foi construída.

Métodos aceitáveis (escolher um, com o material que a escola tem):

| método | mede | pré-requisito | não mede |
|---|---|---|---|
| volume deslocado + balança | d = m/V | balança e recipiente graduado | amostra que absorve água |
| flutua/afunda em água | d > 1 g/cm³ | recipiente com água | valor exato da densidade |
| proveta com marcas feitas à mão | volume por diferença | régua + caneta | precisão abaixo de ~2 mL |
| peneira por granulometria | tamanho de partícula | peneiras | densidade |
| condutividade com multímetro | conduz ou não | multímetro e amostra limpa | valor de densidade |
| teste de chama | identifica metal | bico de Bunsen + segurança | materiais orgânicos |

## Passo 3 — desenhar

`~/labmaker/prancha/gerar_prancha_v4.py <plano_id> <indice_etapa> <saida>`

O v4 chama a definição (com o `validar()` do passo 2), e só depois pede peças e
sequência. Duas páginas:

1. **Vista explodida** com cotas (linha de medida com setas), lista de peças e
   sequência de montagem.
2. **Vista montada** + **Como funciona** + **corte da medição** + conferência de
   peças.

Regras de conteúdo do desenho:

- **O `funcionamento` da página 2 é o da definição aprovada, nunca um texto novo.**
  Fonte única: `dados["funcionamento"] = definicao["como_funciona"]`. Quando a
  página 2 reescreve, o texto passa a descrever outro artefato.
- **Artefato que mede por nível/deslocamento exige o quadro de CORTE** — água,
  amostra submersa, nível inicial tracejado, nível final sólido, seta ΔV e a
  conta embaixo ("densidade = massa ÷ ΔV"). Sem o corte o aluno (e o Armando)
  vê peças empilhadas e não entende o que acontece.
- **O corte mostra a física, não só o nível.** Além da amostra que desce, desenhe
  uma segunda amostra menos densa **flutuando na linha d'água** (metade acima,
  metade abaixo): é o que ensina a triagem por densidade. E o recipiente que
  segura líquido precisa do **tampão de vedação** desenhado na base, com rótulo —
  sem ele o desenho contradiz a própria checklist de física.
- **Forma vem do campo `forma`, mas o nome da peça manda em casos especiais:**
  "escala graduada"/"régua" desenha faixa com traços (`_regua`), nunca o fio
  ondulado genérico.

Pipeline de render (roda fora do container, sem depender de rede):

```bash
# 1) gera JSON + 2 SVGs
docker run --rm --network armando_default \
  -v /home/armando/backend:/app:ro -v /home/armando/labmaker/prancha:/opt/prancha \
  --env-file /home/armando/backend/.env -e POSTGRES_HOST=labmaker_db -w /app \
  armando-api:deploy-v8.1 python /opt/prancha/gerar_prancha_v4.py 992 4 /opt/prancha/saida
# 2) SVG -> PNG (prova visual) e PDF A4 paisagem, por página
#    uv run --with playwright ... goto(file://..._p1.svg); screenshot(); pdf(format="A4", landscape=True)
# 3) junta as páginas com pypdf -> prancha_<id>_<etapa>.pdf
```

**Conferir com `vision_analyze` antes de entregar** — cada página, procurando
texto cortado, sobreposição e número de peça solto do desenho. O erro de
legibilidade não aparece no código, só na imagem.

## O teste de legibilidade (o que reprovou duas versões)

Desenho esteticamente bom e incompreensível é entrega falha. Antes de entregar,
leia a página 2 **como aluno**, e responda em voz alta às quatro perguntas que
ele vai fazer:

1. **O que é essa peça?** (o "T" no topo não pode ser um mistério — nome e
   material ao lado de cada peça desenhada)
2. **De que material é e como se constrói?**
3. **Como isso se fixa no resto?** (abraçadeira, parafuso passante, cola, encaixe)
4. **Fica em pé ou deitado?** (posição do artefato na bancada)

Se qualquer uma ficar sem resposta no desenho, a prancha volta. E quando o
usuário disser "entendi as peças, mas não como funciona", o conserto é
acrescentar o mecanismo em imagem (corte, níveis, fluxo numerado) — não
melhorar o traço.

## Vista montada: peça no lugar, não peça encostada

Peças encostadas uma sobre a outra continuam sendo uma pilha — e uma pilha não
responde nenhuma das quatro perguntas. A vista montada tem de mostrar o artefato
**montado na posição de uso**:

- tubo **em pé**, apoiado no suporte de MDF, com o fundo vedado visível;
- **fixação desenhada** (cinta/abraçadeira, parafuso atravessando chapa e tubo,
  batente colado) — é a primeira pergunta do aluno e a que mais falta;
- **régua/escala uma vez só**, colada na lateral do tubo, e o corte usando a
  mesma escala (duas escalas diferentes no mesmo desenho confundem);
- cada número apontando para **o lugar onde a peça vai**, não para uma peça solta
  ao lado da pilha.

**Decidir a posição antes de desenhar.** Se o artefato mede nível de líquido, o
recipiente fica em pé e precisa de fundo vedado — peça que muitas vezes não está
na lista. Nesse caso ela entra na lista (tampa, pé de PVC, cola de vedação) ou o
método não se sustenta; nunca desenhar um tubo aberto em pé com água dentro.

## Decisão de arquitetura (não reabrir)

Para validar o conteúdo científico **não** se cria um agente com persona de
professor: é a mesma IA com outro prompt, erra com mais confiança. O que
funciona é este skill + bloqueio determinístico no código + validação humana
final. Não existe fonte científica além dos cadernos de SC e da BNCC; a
professora de Química da escola é a única instância que aprova o método.

## Desenho: geometria e detalhes

Ver `references/desenho-svg.md` para o layout das duas páginas, o corte de
medição, as cotas e as formas.

## Onde o desenho nasce no produto (backend)

O desenho que sai na SD **não** é esta prancha: é um diagrama de blocos.

- prompt: `app/prompts/dep_system.txt` (v8, regra 10) — o modelo devolve
  `esquema_nos` (5–12 nós com id/rótulo/tipo/conexões/nota) e é proibido de
  devolver `svg`;
- pintura: `app/renderers.py::_svg_dos_nos` — código determinístico, só
  `rect`/`line`/`text`, caixas ligadas por linhas;
- validação: `app/dep_validators.py::validar_esquema_nos` (`validar_svg` ficou
  só como legado);
- eletrônica: `app/kit_hardware.py::render_mapa_svg`, pipeline separado.

A prancharia isométrica nasceu **fora** do produto (`~/labmaker/prancha/`, com
os geradores `gerar_prancha_vN.py`) e agora tem versão **dentro** do backend:
`app/prancha/` (geometria isométrica, cena, render, física, definição, api),
liberada pela flag `PRANCHA_V2`, **ligada em produção**. Com a flag off a rota
`GET /api/sd/{id}/prancha/{etapa}` responde 404 e a flag é o único desligamento
de emergência necessário; com ela on, o portal mostra o botão na aba Apoio.

- **A tela não decide a etapa.** `etapa` aceita número **ou `auto`**, e `auto` é o
  padrão: `resolver_etapa` → `etapa_de_montagem(plano, dep)` procura nos títulos/
  descrições dos passos (e no papel das equipes, no formato antigo) as palavras
  montagem, montar, construção, protótipo, fabricação, execução; sem pista, usa a
  última etapa. Botão que abre etapa fixa (era 5) acerta por sorte numa SD e erra
  na seguinte.
- **Flag decide a UI.** O botão só aparece quando `GET /api/sd/prancha/status`
  devolve `{"ativo": true}`; não esconder por constante no frontend, senão
  religar/desligar exige build.
- **A prancha também é apoio.** Ela entra anexada ao documento de apoio
  (`GET /api/sd/{id}/materiais`), que é a fonte da impressão **e** do e-mail —
  não deixar o desenho só atrás do botão. Duas consequências aprendidas:
  sem RA gerada o apoio responde **só a prancha** (antes dava 404 e derrubava a
  aba inteira); e a validação visual **não** roda nesse caminho (reprovar a IA
  faria a aba sumir com o professor olhando para ela), só no botão.
- **Cabeçalho da SD carrega componente e tema.** `render_md` imprime
  `Componente curricular` (campo `componente`; vazio → primeiro de `componentes`)
  e `Tema`. SD nova não grava `tema`: ele vem de `_tema_ancora.cenario_contexto`
  (frase de `CENARIOS_CONTEXTO` em `app/main.py`), e plano sem âncora fica sem a
  linha — nunca inventar tema para preencher.

Ao falar com o usuário, não confundir os três desenhos: o diagrama de nós da SD
(DEP), a prancha isométrica dentro do produto e os geradores soltos em
`~/labmaker/prancha/`.

## Definição tipada — o artefato tem tipo, papéis e fixações

A definição (passo 1) declara, além do mecanismo:

- `tipo`: **recipiente** | **eletronico** | **estrutura**;
- `componentes`: cada material com **papel** (sensor, controlador, leitura,
  recipiente, estrutura);
- `fixacoes`: peça → onde (base/lateral/tampa/tubo) → **parafuso | cola |
  encaixe | abraçadeira**.

Reprovar a definição quando um componente sem papel "estrutura" não tiver
fixação declarada, quando faltar a grandeza, ou quando o tipo não for um dos três.

- **O tipo vem do `produto_final` da SD antes de tudo.** Todo plano tem
  `produto_final.{descricao,formato}`, escrito na geração com o contexto inteiro —
  é a fonte mais fiel do que o aluno vai construir. Ordem de decisão:
  (1) `tipo_pelo_produto_final(plano)` lê esse texto; (2) eletrônica nos materiais;
  (3) tubo/PVC; (4) estrutura. Ler só os materiais faz a mesma SD aparecer como
  `estrutura` numa rodada e `eletronico` na outra.
- **`produto_final` silencioso não é erro de leitura.** Muitos planos dizem só
  "protótipo físico e relatório digital", sem sensor nem tubo: aí a decisão cai
  nos materiais, e painel solar com multímetro/LED é eletrônico de verdade. Não
  forçar tipo quando o texto não decide — devolver vazio e seguir a hierarquia.
- **Eletrônica vence tubo** (quando o produto final não decidiu). SD com sensor,
  Arduino, protoboard ou multímetro é `eletronico` mesmo que também tenha cano de
  PVC — a página 2 mostra o fluxo de leitura, não o corte de volume.
- **O sensor desenhado é o que mede a grandeza declarada.** LM35 → temperatura;
  ultrassônico → distância; LDR → luminosidade. Sensor e grandeza divergentes é
  defeito de conteúdo, e o validador visual pega.
- Sem LLM (ou definição reprovada), cair numa **heurística determinística** na
  mesma ordem do tipo (produto final → eletrônica → tubo → estrutura). Nunca
  seguir para a cena sem definição.
- **Registrar a origem da decisão** (`tipo_origem: produto_final` quando o texto
  da SD mandou, `tipo_forcado_por_materiais` quando foram os materiais): sem isso
  não há como auditar por que duas SDs iguais saíram com tipos diferentes.

## Gerador dinâmico: material classificado não é artefato

Montar a cena classificando os materiais da SD (MDF → placa, tubo → tubo,
Arduino → bloco) produz geometria válida e conteúdo vazio: uma SD de qualidade
da água sai como caixa de madeira com quatro placas, e o validador visual
reprova com "artefato sem relação com o texto" — com razão.

- A cena deriva da **definição aprovada** (o que entra, o que acontece, o que se
  lê no fim). A lista de materiais só fornece as peças.
- SD que não declara a grandeza medida: o desenho escreve "a definir pela
  equipe". Repetir o objetivo geral no quadro "O que mede" engana o aluno.
- **Base ausente da lista usa a chapa do inventário, nunca material inventado.**
  Sem placa declarada, a cena usa MDF 3 mm 30×50 cm do estoque do Maker e a peça se
  chama **"Bancada de apoio"**. "Placa sintética" foi reprovada: o professor lê o
  desenho, procura na prateleira e não existe. Faltando material, use um item real
  do inventário ou escreva que está a definir.
- Página 2 segue o **tipo do artefato**: recipiente → corte com níveis; artefato
  **eletrônico** → **esquema de ligação em vista superior, estilo Fritzing**, com
  os moldes reais dos componentes encaixados na protoboard e fios coloridos por
  função (o padrão aprovado; a cadeia Sensor → Controlador → Leitura → Registro é
  só o plano B quando não há molde); estrutura sem recipiente → **vista montada**
  com os títulos reais dos passos da RA. Corte frontal em SD sem recipiente
  inventa um artefato que a SD não pede.
- **Molde de terceiro exige licença e teste de render.** Os SVGs do Fritzing são
  CC-BY-SA: o rodapé escreve a atribuição e a pasta de moldes leva `NOTICE.md`.
  Antes de considerar pronto, abrir a página no Chromium — SVG externo com
  `xlink:href` sem namespace derruba o documento inteiro (receita completa na
  skill `maker-blueprint`).
- Acessório preso ao tubo (régua, abraçadeira) **não entra na explosão** — fica
  na posição real, senão aparece pendurado no ar a meio metro do artefato.
- O gerador roda o validador de física e **recusa** cena com peça sem apoio, em
  vez de desenhar assim mesmo e deixar o professor descobrir.
- **Sensor longe da amostra não mede nada.** Na cena eletrônica, o recipiente de
  amostra entra ao lado do sensor que lê (e o sensor escolhido é o que mede a
  grandeza declarada). Componentes em fila sem o que eles medem viram bancada de
  exposição, não artefato.

## Antes de entregar: auditar pelo maker-blueprint

O checklist de física (tubo em pé sem fundo, régua solta, chapa reta chamada de
"L", parafuso sem porca), as regras de isométrico, o teste das dez perguntas do
aluno e a receita do portão visual automático estão na skill
**`maker-blueprint`** (arquivo `validacao-visual` da pasta `references`). Rodar
aquele checklist antes de mostrar a prancha — o teste de legibilidade abaixo é o
resumo dele, não a lista completa.

## Densidades de referência (para o teste de viabilidade)

Água 1,00 · álcool etílico 0,79 · óleo de cozinha 0,92 · madeira 0,4–0,9 ·
PET 1,35 · PVC 1,40 · vidro 2,5 · alumínio 2,70 · ferro 7,87 · cobre 8,96 g/cm³.

Um método só "distingue" dois materiais se a diferença de densidade for maior
que a incerteza da leitura. Água × óleo (0,08) exige balança; alumínio × PET
(1,35) funciona com flutuação.

## Pitfalls

- **A IA varia entre rodadas.** 4 peças numa, 5 na outra. Fixe o que importa no
  validador (peças, passos), não no prompt.
- **Peça citada no funcionamento precisa existir na lista de peças** — senão o
  texto descreve um artefato diferente do desenhado.
- **Nomes de peça saem sem acento** se o prompt não der exemplo. Sempre dar
  exemplo no sistema ("Tubulação de PVC", "Painéis laterais").
- **Não existe fonte científica além dos cadernos de SC e da BNCC.** A validação
  final é humana (professora de Química); o agente só bloqueia o que é
  demonstravelmente errado.
- **Não prometer desenho técnico.** A prancha é esquemática: mostra ordem,
  proporção e função — não geometria cotada de projeto.
- **Medida que a IA não tem base para estimar vira "a definir pela equipe".**
  Nunca completar cota com número inventado; o `medidas()` só desenha o que está
  escrito no texto.
- **Declarar o `material_faltante` no relatório.** O artefato pode medir menos do
  que a SD promete (ex.: mede volume, mas sem balança não há densidade em g/cm³).
  Isso é decisão de conteúdo da SD, e o Armando precisa saber antes de imprimir.
- **Rodada pequena, com prova visual.** O Armando pede os ajustes em ondas ("vamos
  fazer esse ajuste um pouco mais devagar") e compara lado a lado: entregar 1–3
  mudanças por vez, com a imagem nova, rende mais que um lote grande — o lote
  esconde qual mudança causou o defeito.
- **Versione o gerador em vez de sobrescrever** (`_v2`, `_v3`, `_v4`): o arquivo
  em uso fica intacto e a comparação entre versões continua possível.
- **Pilha não é montagem.** Nem slot fixo (vira outra explodida) nem peças apenas
  encostadas de baixo para cima: a página 2 mostra o artefato em uso, com suporte,
  fixação e orientação. Ver "Vista montada: peça no lugar".
- **Número solto ao lado da peça não localiza nada.** O número marca o ponto de
  montagem no desenho; se ele flutua numa coluna à esquerda, o aluno não sabe
  onde a peça entra.
- **Duas escalas no mesmo desenho = nenhuma.** Régua colada no tubo e traços
  dentro do corte precisam ser a mesma escala, ou o aluno lê valores diferentes
  para o mesmo nível.
- **Posição do artefato é decisão de projeto, não de desenho.** Em pé exige fundo
  vedado; deitado não segura líquido. Resolver antes de gerar e listar a peça que
  a posição obriga.
- **Um bloco por componente distinto.** Repetir o primeiro item da lista (quatro
  "Arduino Uno" iguais) vira quatro caixas idênticas e o validador reprova com
  razão: escolher **um de cada papel** — sensor principal, controlador, display/
  leitura, apoio.
- **Nome longo quebra em duas linhas, nunca corta em N caracteres.** `nome[:22]`
  entrega "Sensor de Distância Ul" e reprova; `textwrap.wrap(nome, 20)[:2]`
  resolve sem perder a identificação da peça.
- **Fixação escrita exige fixador desenhado.** "fixado na base com parafuso" sem
  cabeça, haste e linha de chamada no desenho é reprovado — o texto sozinho não
  mostra onde a peça se prende.
- **Material que é observação não é peça.** Entradas como "Alternativa analógica
  para sensores" ou "a definir" não entram na cena: filtrar antes de classificar.
