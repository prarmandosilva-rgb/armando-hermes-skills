# Desenhos do apoio — prancha de montagem (Opção C), v3 em duas páginas

O documento de apoio deixou de ter texto: **Materiais** carrega a lista, **Apoio** carrega os
desenhos. Desenho aqui não é ilustração decorativa — é a **prancha que a equipe usa na bancada**
para montar o protótipo da etapa.

Decisão do Armando (aprovada): **a IA não desenha, ela estrutura; o código desenha.** A IA devolve
peças (com forma, proporção e medida sugerida), sequência de montagem, funcionamento, ferramentas e
segurança; o renderer monta o SVG. Assim o que está escrito é exatamente o que está no inventário
daquela etapa.

Modelos rejeitados: imagem gerada por IA (inventa peça, erra texto em português dentro da imagem,
não dá para numerar com precisão) e desenho puramente determinístico sem IA (não sabe quais peças
*este* projeto usa).

## Fluxo

1. Ler o contexto da etapa na RA: `dep_json['equipes'][i]` → `artefato`, `papel`, `materiais`,
   `responsabilidades`, mais `plano_json['produto_final']` (`descricao`, `formato`) e o título.
2. Uma chamada de LLM (`llm.gerar_json`, temperatura ~0,3) com o schema abaixo — **sem** chamada de
   imagem.
3. Validar a resposta em código (rede de segurança, não confiar no modelo).
4. Renderizar **duas páginas** SVG determinísticas e juntar num único PDF A4 paisagem, margem 0.
5. Renderizar o PDF em PNG (`device_scale_factor=2`) e **olhar a imagem** antes de entregar. Cada
   defeito real desta prancha apareceu na revisão visual e em nenhum teste: passo truncado com "…",
   texto sem acento, medida cortada na coluna e "vista montada" com vãos. Desenho gerado por código
   também precisa de olho humano — o SVG válido não garante prancha legível.

Arquivos, de propósito separados:

- `prancha_svg2.py` — puro: `pagina_explodida(dados, rodape)` e `pagina_montado(dados, rodape)`
  devolvem SVG. Sem banco, sem rede, sem LLM.
- `gerar_prancha_v3.py` — banco + modelo + escrita dos arquivos. Chame
  `python gerar_prancha_v3.py <plano_id> <índice_da_equipe> <dir>` dentro do container da API
  (montado em `/opt/prancha`, nunca em `/app`).

**Iterar layout sai de graça:** o `.json` fica salvo junto dos `.svg`, então mudança de desenho é
re-render (`sys.path.insert(0, '/opt/prancha'); from prancha_svg2 import pagina_montado`) sem nova
chamada de modelo. Só volte ao modelo quando o *schema* mudar — e, ao evoluir um protótipo já
existente, grave versão nova (`_v2.py`, `_v3.py`) em vez de brigar com a sobrescrita de arquivo: a
versão anterior continua servindo de referência do que já funcionava.

## Schema pedido ao modelo (v3)

```json
{
  "titulo_peca": "nome curto do artefato (até 50)",
  "pecas": [{"nome": "até 28", "qtd": "5 placas", "material": "MDF 3mm", "funcao": "paredes laterais",
             "forma": "placa|tubo|bloco|parafuso|fio", "proporcao": 0.8,
             "medida_sugerida": "300 x 100 x 3 mm"}],
  "montagem": ["passo no infinitivo, começando pela base"],
  "funcionamento": ["o que entra", "o que acontece dentro", "o que se observa/mede"],
  "ferramentas": ["máx 4"],
  "seguranca": ["2 a 4 itens ligados ao risco real"],
  "observacao": "o que a equipe decide na hora"
}
```

Regras que vão no prompt (todas custaram iteração):

- **4 a 8 peças**, e as **fixações entram como peça própria** (parafusos, cola, abraçadeiras)
  quando a montagem depende delas — sem isso a lista sai com 3 itens e a sequência cita parafuso
  que não existe na legenda.
- **Só materiais citados no contexto.** O teste que pega invenção é comparar `pecas[].material`
  com a lista de `materiais` da etapa.
- **`forma` é vocabulário fechado** (as cinco) e **`proporcao` é o tamanho relativo** (0,25 pequena
  → 1,0 a maior). Sem isso o desenho sai com todas as peças do mesmo tamanho e a prancha não ajuda
  a reconhecer nada.
- **Medida é sugestão, não cota oficial**: use a do contexto quando existir; sem base, escreva "a
  definir pela equipe" em vez de inventar número. O rodapé imprime o aviso.
- **Acentuação é instrução explícita, com exemplos de NOME DE PEÇA** ("Tubulação de PVC", "Painéis
  laterais", "Elementos de fixação"): regra abstrata só ("escreva com acentuação") foi ignorada em
  duas rodadas seguidas; com a lista de nomes corretos o modelo passou a acertar. Resposta sem
  acento vai impressa — trate como erro.
- `montagem` em 4–7 passos, começando pela base e terminando na conferência de estabilidade.
- **`funcionamento` em 3–5 passos curtos** (o que o aluno coloca, o que acontece dentro com a física
  envolvida, o que ele observa/mede no fim) — é o que responde "como isso funciona" na página 2.
  Frase genérica ("funciona bem") não serve.
- **O `funcionamento` só pode citar peças da lista.** Se o artefato precisa de bandeja, rampa ou
  funil para funcionar, essa peça **entra** na lista de peças. Sem essa regra o texto descrevia
  separação "nas bandejas" e a prancha não tinha bandeja nenhuma — desenho e texto falando de
  objetos diferentes.

## Cotas (desenhadas, não só escritas)

`medidas(texto)` converte `medida_sugerida` em (horizontal, vertical) e o renderer desenha linha de
medida com setas e valor centralizado:

- `"300 x 500 x 3 mm"` → horizontal `500 mm`, vertical `300 mm` (a espessura não vira cota).
- `"comprimento 1,2 m, diâmetro 40 mm"` → horizontal `1,2 m`, vertical `Ø 40 mm`.
- `"a definir pela equipe"` → **nenhuma cota**, de propósito. Cota inventada é pior que cota
  ausente: a equipe corta pelo número.
- Só desenhe cota do que o texto afirma; se o formato não casar com o regex, a peça fica sem cota e
a medida continua legível na legenda — nunca preencha por estimativa.

## Página 1 — explodida com cotas

A4 paisagem, duas colunas, viewBox 1000×700:

- **Esquerda:** vista explodida, uma peça por faixa, numerada de baixo para cima, chamada tracejada
  até a legenda, cota horizontal sob cada peça e vertical à esquerda. Cada forma tem seu desenho:
  placa com topo deslocado (perspectiva), tubo como corpo + elipses nas pontas + eixo tracejado,
  bloco com frente/topo/lateral, parafuso com cabeça e haste, fio como curva. Largura vem de
  `proporcao` (90–240 px).
- **Direita:** `Peças` (n · nome | quantidade — medida), `Sequência de montagem` numerada,
  `Ferramentas`, `Antes de começar` com ☐, e a observação.
- **Rodapé:** quadro tracejado **"Croqui da equipe"** e a nota de que cotas e medidas são sugestão.

## Página 2 — montada, funcionamento e conferência

- **Vista montada:** as peças são empilhadas **encostadas** (3 pt entre elas), de baixo para cima,
  com o mesmo desenho de forma e a numeração da página 1 — é a montagem, não uma segunda explosão.
- **Seta "sentido do fluxo"** ao lado da pilha, de cima para baixo, quando há `funcionamento`.
- **`Como funciona`** numerado na coluna da direita, um item por passo do `funcionamento`.
- **`Conferência das peças antes da aula`:** ☐ por peça com a quantidade à direita, mais as linhas
  "Conferido por" e "Data" — é a folha que o professor usa para separar material antes da turma
  entrar.
- Rodapé: aviso de que é desenho esquemático (mostra ordem e função, não a geometria exata).

## Pitfalls de render

- **Nunca truncar texto de instrução com "…".** Passo cortado no meio ("…do aparat…") inutiliza a
  prancha; quebre por palavra (`quebra(texto, largura)`) e emita uma `<text>` por linha, com
  recuo nas continuações.
- **A coluna de quantidade/medida também quebra, não corta.** Cortar em 40 caracteres comia
  justamente o número ("comprimento 1,2 m, diâmetro 40…") — o dado que a equipe usa para cortar.
  Quebre em 2–3 linhas de ~30 caracteres, deslocando o `y` das linhas extras. Só o **nome curto da
  peça** pode ser truncado.
- **Vista "montada" com peças em slots fixos não é montada.** Distribuir as peças em faixas iguais
  de altura (a mesma conta da página 1) devolve outra vista explodida, com vãos entre as camadas.
  Empilhe somando alturas a partir da base e descontando o gap, senão o professor vê duas explosões
  e não entende qual é a montagem.
- **Nota de rodapé tem de casar com o que o render faz.** Escrever "medidas em itálico" quando o
  texto sai em fonte normal (ou o contrário) faz o professor procurar formatação que não existe;
  ao mexer no rodapé, confira a asserção contra o SVG gerado.
- **Legenda em duas colunas precisa de largura fixa por coluna**: nome à esquerda, detalhe à
  direita com x fixo — texto corrido empurra a coluna e encosta na vista explodida.
- **SVG → PDF em duas páginas**: `page.pdf(format="A4", landscape=True, print_background=True,
  margin=0)` por página e depois `pypdf.PdfWriter` juntando `_p1.pdf` + `_p2.pdf`; confira
  `len(PdfReader(final).pages) == 2`. Uma página só no arquivo final significa que a segunda não
  foi anexada; três significa que uma vista estourou a altura.
- **Validar antes de desenhar**: 2–8 peças, 3–7 passos, cortar `funcionamento` em 5,
  `ferramentas`/`seguranca` em 4; resposta abaixo disso é `SystemExit`, não prancha pela metade.
- **Número de peças varia entre rodadas** (4 numa, 5 noutra) com o mesmo prompt: é variabilidade do
  modelo dentro da faixa 4–8, não bug de validação. Compare o *conteúdo* com o inventário da etapa,
  não a contagem entre execuções.

## Limitações atuais (dizer ao usuário, não esconder)

- A vista é **esquemática**: mostra ordem, proporção e função, **não** a posição real de cada peça
  (o tubo aparece empilhado sobre as paredes, não atravessando).
- As cotas são as medidas **sugeridas** pela IA, não medidas tiradas do objeto: onde ela não tinha
  base, a peça fica sem cota e a legenda diz "a definir pela equipe".
- Custo: uma chamada por prancha; o desenho em si não custa nada e é reprodutível a partir do JSON.

## Próximos incrementos (não implementados)

- Plugar no produto: botão "Gerar prancha" na aba Apoio por etapa de montagem, com o PDF saindo no
  Imprimir (hoje é protótipo em `~/labmaker/prancha/`, fora do repo).
- Posição real das peças na vista montada (layout por encaixe, não por empilhamento).
- Gerar prancha para as outras etapas que também montam algo.
