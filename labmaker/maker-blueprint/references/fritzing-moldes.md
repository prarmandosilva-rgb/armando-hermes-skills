# Moldes vetoriais estilo Fritzing (vista superior)

Para artefato eletrônico, a página 2 mostra o componente **visto de cima**, com
os moldes reais do Fritzing, encaixados na protoboard e ligados por fios
coloridos. Nada disso é desenhado à mão: são SVGs de terceiros, otimizados e
cacheados.

## Origem e licença (obrigatório)

Repositório `fritzing/fritzing-parts`, pasta `svg/core/breadboard`.
Licença **CC-BY-SA 3.0** — o rodapé da prancha precisa escrever
"Moldes: Fritzing parts library (CC-BY-SA 3.0)", e a pasta de moldes leva um
`NOTICE.md` com a tabela arquivo → original.

Arquivos que cobrem o kit do LabMaker:

| componente | arquivo |
|---|---|
| Arduino Uno | `arduino_Uno_Rev3_breadboard.svg` |
| protoboard meia | `Half_breadboard56a.svg` |
| LCD 16x2 | `sparkfun-displays_lcd-16x2_breadboard.svg` |
| LM35 | `lm35.svg` |
| HC-SR04 | `hc-sr04_bf8299a_002.svg` |

Listar antes de baixar (o repo tem milhares de arquivos e a API pagina):

```bash
curl -s "https://api.github.com/repos/fritzing/fritzing-parts/git/trees/develop?recursive=1" \
  | python3 -c "import json,sys; [print(p['path']) for p in json.load(sys.stdin)['tree'] if p['path'].endswith('.svg') and 'breadboard' in p['path']]"
```

## Otimizar (600 KB → ~180 KB)

```bash
npx --yes svgo@3 --multipass --precision=1 entrada.svg -o saida.svg
```

Sem isso a prancha passa de meio megabyte e a impressão trava.

## Duas armadilhas que só aparecem na imagem

1. **Namespace `xlink`.** Os SVGs do Fritzing usam `xlink:href` (gradientes).
   Ao extrair o conteúdo interno e reinserir na nossa página, o Chromium aborta
   com *"Namespace prefix xlink for href on linearGradient is not defined"* e a
   página inteira vira uma tela de erro. Corrigir nos dois lados: declarar
   `xmlns:xlink="http://www.w3.org/1999/xlink"` no `<svg>` da prancha **e**
   trocar `xlink:href=` por `href=` no conteúdo importado.
2. **`viewBox` desaparece.** O svgo remove o `viewBox` quando é redundante com
   `width`/`height`. Sem `viewBox`, o loader cai num default 100×100 e o molde é
   escalado ~3×, vazando da folha. Ao ler o arquivo, reconstruir
   `viewBox="0 0 <width> <height>"` a partir dos atributos quando ele não existir.

## Loader e cache

- `carregar(nome)` devolve `(viewBox, conteúdo_interno)` com `lru_cache`: o
  arquivo é lido e limpo **uma vez** por processo; a prancha continua
  determinística.
- `encaixar(nome, x, y, largura)` devolve `<g transform="translate(...) scale(...)
  translate(-vx,-vy)">` — respeitar a origem do viewBox, não assumir `0 0`.
- `altura_de(nome, largura)` mantém a proporção; nunca esticar o molde para caber.

## Composição da página

- **Componentes encaixados na protoboard**, como no Fritzing — não flutuando ao
  lado. Desenhar a protoboard primeiro e os componentes por cima.
- Rótulo solto embaixo de cada molde colide com os fios. Usar **marcador
  numerado** (círculo verde com o número) + legenda de peças em uma linha.
- Fios: Bézier cúbica pino→pino, pontos de controle deslocados para baixo com
  deslocamento crescente por índice (`30 + i*9`) para os fios abrirem em leque em
  vez de virarem um chicote.
- Cores fixas: `#d32f2f` +5V, `#212121` GND, uma cor por sinal (amarelo A0, azul
  D9, verde D10, roxo SDA, ciano SCL) + legenda de cores na página.
- Quadros "o que mede" / "o que NÃO mede" à direita, abaixo dos moldes.

## Limite conhecido (dizer ao usuário, não esconder)

Os fios chegam ao **bloco de pinos**, não ao pino exato: as frações de
`PINOS` são aproximações da caixa do molde. Para acertar o pino, os conectores
estão declarados no `.fzp` correspondente (geometria `breadboardView`), que é a
fonte para gerar as coordenadas em vez de estimá-las.
