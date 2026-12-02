# Renderer SVG isométrico — receita e armadilhas

Vale para qualquer gerador de prancha desenhada por código (não por modelo).
Tudo aqui saiu de iteração real com `vision_analyze`: cada regra corrige um
defeito que passou pelos testes automatizados e só apareceu na imagem.

## Projeção

```python
COS30, SEN30 = 0.8660254, 0.5
def iso(x, y, z):
    return ((x - y) * COS30, (x + y) * SEN30 - z)   # z para cima
```

Círculo em isométrico: elipse com `rx = r`, `ry = 0.577 * r` (aproximação usual;
documentar que é aproximação).

## Oclusão — ordenar faces, não peças

Juntar as faces de **todas** as peças numa lista e ordenar por profundidade
(`x + y + z` do centro da face) antes de pintar. Desenhar peça por peça faz uma
placa de trás cobrir a da frente assim que elas se sobrepõem na explodida — e o
defeito é invisível nos testes, óbvio no papel.

## Explosão

- Deslocamento = `indice * vao_fixo` (5–6 cm). **Não** acumular a altura das
  peças: um tubo de 35 cm empurra as chapas para fora da folha e a escala de
tudo encolhe.
- Vão pequeno (< ~2 cm) devolve a pilha ilegível; vão grande (> ~8 cm) afasta as
  peças e some com a noção de conjunto. 5,5 cm é o meio-termo que funcionou.
- Escala: calcular o bbox de todas as faces e mapear para a área útil, reservando
  ~48 px à esquerda para os balões e ~310 px à direita para a legenda.

## Balões numerados

- Um balão por peça, **ao lado do bbox da própria peça**: à esquerda quando a peça
  é larga, à direita quando é estreita (tubo, régua) — senão a linha de chamada
  atravessa o desenho inteiro.
- Garantir separação mínima de ~24 px entre balões.
- Coluna única com `clamp` de y empilha vários balões no mesmo ponto e **duplica
  números** (dois "6", dois "2"): o clamp colapsa alturas diferentes.

## Cotas

- Ancorar na **aresta da frente** da peça (`y + d`). A aresta de trás projeta-se
  no meio da placa e a linha de medida parece flutuar sobre ela.
- Linha de extensão curta + linha de medida com setas nas duas pontas; texto fora
  do objeto; decimal com vírgula (`f"{v:.1f}".replace(".", ",")`).
- Clampar a cota dentro da folha (não encostar no rodapé).

## Fixação

- Marca de junta: traço curto (~14 px) na emenda + rótulo com retângulo branco
  atrás (halo) para não sumir quando cai sobre o tubo.
- Só desenhar quando o vão entre as duas peças for pequeno (≤ ~26 px). Vão grande
  = peça explodida longe; a seta no meio do nada parece objeto solto.
- Caso contrário, a fixação vai na legenda: `fixação: parafuso`.

## Guias de montagem

Linha tracejada vertical dos cantos inferiores da peça até o topo da peça de
destino (base), com traço curto horizontal no ponto de contato. Se a linha
atravessar o bbox de outra peça, pular aquela guia.

## Corte de funcionamento

- Recipiente: retângulo externo + cavidade interna; marcas de escala na parede.
- **Nível inicial tracejado**, **nível final sólido**; fluido preenchido até o
  nível final; rótulos dentro do recipiente (fora, batem na caixa de texto).
- Seta **ΔV** fora do líquido, com as duas pontas.
- **Duas amostras**: a densa apoiada no fundo (afunda) e a leve cruzando a linha
  d'água (metade acima, metade abaixo). Uma amostra só não ensina triagem por
  densidade.
- **Tampão de vedação** hachurado na base do recipiente, com rótulo — sem ele o
desenho contradiz a física. Desenhe o tampão de **parede a parede** (largura =
cavidade interna): deixá-lo menor que a parede faz o validador (com razão) ler
que a água escapa pela lateral.
- **Sem recipiente não existe corte.** SD sem tubo/caixa que segure líquido não
recebe corte frontal: desenhe a **vista montada** (peças na posição real, sem
explosão) e a lista de passos da RA. Um corte genérico inventa um artefato que a
SD não pede.
- **Vista montada: a tampa vira contorno tracejado** (cutaway). Caixa fechada
esconde o interior e o aluno não vê onde os componentes ficam.
- Régua: primitiva **vertical** (fina em x, marcas na face +y). A primitiva
  "deitada ao longo de x" não serve para nível de líquido.

## Esquema funcional (plano B da página 2 eletrônica)

O padrão aprovado para artefato eletrônico é o **esquema Fritzing em vista
superior** (`references/fritzing-moldes.md`). A cadeia em caixas abaixo só entra
quando não existe molde para os componentes da SD.

- Quatro caixas em cadeia horizontal — **Sensor → Controlador → Leitura →
  Registro** — com setas curtas entre elas, o título em verde, o nome real do
  material abaixo (quebrado em duas linhas) e o papel embaixo da caixa.
- Nome por papel: **display/LCD manda em "Leitura"**; régua só entra quando não
  existe display. Sensor é o `sensor_principal` da definição — o que mede a
  grandeza declarada, não o primeiro "sensor" da lista.
- Croqui inferior: bloco do sensor apoiado na base, com **parafusos desenhados**
  (cabeça + haste + elipse) e linha de chamada tracejada do texto "fixado na
  base com parafuso" até o parafuso. Fixação só escrita é reprovada.
- Sem ΔV, sem níveis, sem tampão: esses elementos pertencem ao corte de
  recipiente e, aqui, inventam um artefato que a SD não pede.

## Volumes internos (água dentro de recipiente)

A água some quando desenhada junto com a peça: a face de topo da base tem
profundidade maior (`x + y + z`) e é pintada **depois**, cobrindo o azul. Regras:

- desenhar o recipiente com `fill="none"` (só arestas) e a água como faces
  próprias com ordem artificialmente alta (ex.: `900 + ordem`);
- redesenhar o **contorno** do recipiente por cima da água (`950 + ordem`), senão
  o azul come a aresta e o objeto parece uma caixa flutuando;
- água com **corpo**, não só tampa: superfície + duas faces laterais visíveis dão
  volume; uma elipse/polígono azul sozinho lê como tampa solta;
- rótulo curto ("água") dentro do volume, na cor escura da família.

## Layout montado (sem explosão)

Para cenas que devem parecer o artefato em uso (eletrônica, estrutura apoiada):

- `explodir=False` na cena e `z` real em todas as peças;
- distribuir em fila com margem (~2,5 cm) das bordas — componente encostado na
  borda parece que vai cair;
- se a soma das larguras + folgas passar da base, **reduzir todas
  proporcionalmente** (`fator = disponivel / total`) antes de posicionar; sem isso
  as peças se sobrepõem na projeção mesmo com coordenadas corretas;
- o acessório que lê (sensor) fica ao lado do que é lido (recipiente de amostra),
  não no fim da fila.

**Cuidado ao reconstruir a cena:** funções de correção que devolvem `Cena(...)
novo` precisam copiar **todos** os campos (`explodir`, `tipo`, `definicao`). Um
campo esquecido volta ao default e a cena montada reaparece explodida — o defeito
só é visível na imagem, porque os testes de física continuam passando.

## Determinismo

Sem `random`, sem relógio, sem iteração de dicionário; formatar números com
`f"{v:.1f}"`. Teste de ouro: duas chamadas produzem a mesma string byte a byte.

## Render para prova visual

```bash
uv run --with playwright --with pypdf python - <<'EOF'
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b = p.chromium.launch(headless=True, args=["--no-sandbox"])
    pg = b.new_page(viewport={"width": 1000, "height": 700}, device_scale_factor=2)
    for n in ("p1", "p2"):
        pg.goto(f"file:///caminho/{n}.svg"); pg.wait_for_timeout(250)
        pg.screenshot(path=f"/caminho/{n}.png")
        pg.pdf(path=f"/caminho/{n}.pdf", format="A4", landscape=True,
               print_background=True,
               margin={"top": "0", "bottom": "0", "left": "0", "right": "0"})
    b.close()
EOF
```

Juntar as páginas com `pypdf.PdfWriter`/`PdfReader`.

## O que os testes não pegam

Determinismo, contagem de elementos e viewBox passam com desenho ilegível. Só a
imagem mostra: número repetido, rótulo atrás do tubo, cota sobre a peça, seta no
vazio, peça fora da folha. Sempre renderizar e olhar as duas páginas antes de
entregar.

Ao escrever o teste, conte o **atributo** que desenha o elemento
(`stroke="#8a4b12"`), não a cor solta: quando a legenda passa a usar a mesma cor
no texto, `count('fill="#8a4b12"')` conta rótulo como se fosse seta e o teste
reprova código correto.
