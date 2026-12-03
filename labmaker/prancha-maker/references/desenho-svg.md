# Desenho da prancha — layout, corte e formas

Detalhe de implementação de `~/labmaker/prancha/prancha_svg2.py`. Só o que não
cabe no SKILL.md.

## Tela e divisão das páginas

Folha SVG `L=1000, A=700` (A4 paisagem), coluna de desenho à esquerda (`CX=250`,
faixa `TOPO=104` a `BASE=560`) e coluna de texto a partir de `X_LEGENDA=486`.
Impressão: Playwright `pdf(format="A4", landscape=True, print_background=True,
margin 0)` + `pypdf` para juntar as duas páginas.

## Página 1 — explodida

- Peça centralizada em `CX`, uma por faixa vertical igual (`(BASE-TOPO)/n`).
- Círculo numerado verde à esquerda de cada peça, linha fina ligando ao texto.
- **Cotas**: `_cota_h` (embaixo da peça) e `_cota_v` (à esquerda). O texto vem de
  `medidas()` — regex sobre `medida_sugerida`:
  - `"300 x 500 x 3 mm"` → horizontal `500 mm`, vertical `300 mm`;
  - `"comprimento 1,2 m, diâmetro 40 mm"` → horizontal `1,2 m`, vertical `Ø 40 mm`;
  - `"a definir pela equipe"` → não desenha cota (nada de número inventado).
- Legenda: nome (30 chars) e, na coluna da direita, quantidade + medida quebradas
  em linhas de 30 chars — cortar com `…` esconde justamente a medida.
- Rodapé: aviso de que as cotas são **sugestão** da IA.

## Página 2 — montada, funcionamento, corte

- **Pilha montada**: de baixo para cima, `y -= h` com 3 pt entre peças. Slot fixo
  faz parecer outra explodida.
- **Seta de fluxo** à esquerda da pilha, vertical, com o rótulo rotacionado.
- **Corte de medição** (`_corte_medicao`), quando o texto menciona nível, água ou
  deslocamento:
  - retângulo do recipiente; água até o nível inicial; faixa mais escura entre
    nível inicial e final (o volume deslocado);
  - amostra **totalmente abaixo do nível final** (submersa) — se ela cruzar a
    linha, o desenho sugere que ela flutua;
  - nível inicial tracejado, nível final sólido verde, rótulos à direita;
  - seta ΔV **fora do líquido**, à esquerda, com duas pontas — dentro da água ela
    some;
  - traços de escala na borda interna direita do tubo.
- **Blocos de texto**: "O que o artefato mede" e "O que ele NÃO mede" (vindos da
  definição), depois a conferência de peças com ☐ e campo "conferido por".

## Formas

`placa` (chapa em perspectiva), `tubo` (cilindro com elipses nas pontas),
`bloco` (volume com três faces), `parafuso` (cabeça + haste), `fio` (curva),
`_regua` (faixa com traços, usada para escala/régua independente do campo
`forma`).

Escolha por `_forma_da_peca(p)`: nome contendo "escala" ou "régua" força
`_regua`; caso contrário usa `forma`.

## Vista montada de verdade — layout

Receita para artefato que mede nível de líquido (o caso que reprovou a pilha).
Coordenadas na mesma folha `1000x700`.

- **Chapa de base** horizontal em `y≈470`, largura ~260, `placa`.
- **Dois montantes** verticais saindo da base (um par, formando U — não "L"
  solto), altura ~200, largura ~22 cada, afastados ~120.
- **Tubo em pé** entre os montantes: `rect` de ~44 de largura por ~200 de altura,
  com elipse no topo e **fundo fechado** (elipse cheia) na base.
- **Água** dentro do tubo até ~60% da altura, com a **amostra submersa** abaixo do
  nível; o nível final acima do inicial.
- **Fixação**: duas cintas/abraçadeiras curtas (retângulo fino) atravessando tubo
  e montante, uma em cima e uma embaixo, com parafuso visível. Sem isso o aluno
  não sabe como o conjunto se segura.
- **Régua colada** na lateral direita do tubo (faixa `_regua` vertical, traços
  para dentro), única no desenho; o corte repete a mesma escala.
- **Rótulo por peça no lugar**: nome curto + material em texto de 9 pt junto da
  peça ("tubo PVC 40 mm", "chapa MDF 3 mm", "abraçadeira"), não só na legenda.
- **Setas de fluxo dentro do tubo** (entrada da amostra, deslocamento do nível),
  não ao lado do desenho.

Se o artefato não usa líquido, a montagem segue a mesma lógica: peça na posição
de uso, apoio visível, fixação visível, movimento/fluxo desenhado dentro.

## Armadilhas de desenho

- Texto em `x=712` com mais de 30 chars invade a coluna vizinha: sempre `quebra()`.
- `corta(texto, n)` só para rótulo de uma linha; nunca para medida.
- Peça pequena com `proporcao` 0.25 ainda precisa de 90 pt de largura para o número
  caber ao lado.
- Número de peça em círculo: raio 8–9, texto `+3.5` no `y` para centralizar.
