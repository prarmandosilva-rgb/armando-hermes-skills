# Plano de redesenho de tela (portal do professor)

Quando o pedido é "deixa a Home/tela X mais bonita" ou "sugere um estilo", a
entrega é **plano escrito**, não código: o Armando aprova a direção antes de
qualquer editor tocar no frontend.

## Antes de propor qualquer coisa

1. **Screenshot do estado atual**, desktop e 390 px. Não descrever a tela de
   memória: o que está no ar costuma divergir do que o código sugere.
2. **Medir contraste do par texto/fundo que já existe**, em vez de opinar sobre
   "parecer datado". Fórmula (WCAG 2.1, sRGB):

```python
def lum(h):
    h = h.lstrip("#"); r, g, b = [int(h[i:i+2], 16)/255 for i in (0, 2, 4)]
    f = lambda c: c/12.92 if c <= 0.03928 else ((c+0.055)/1.055)**2.4
    return 0.2126*f(r) + 0.7152*f(g) + 0.0722*f(b)

def contraste(a, b):
    la, lb = lum(a), lum(b); hi, lo = max(la, lb), min(la, lb)
    return round((hi + 0.05)/(lo + 0.05), 2)
```

Números medidos na paleta do portal (02/12/2026) — úteis como referência de
quais tokens já são seguros:

| par | razão | veredito |
|---|---|---|
| branco sobre dourado `#f9a825` (o CTA do hero) | 1,97 | **reprova** |
| dourado sobre branco | 1,97 | **reprova** |
| laranja `#ef6c00` sobre branco | 3,08 | reprova para texto pequeno |
| cinza `#9e9e9e` sobre branco | 2,68 | reprova |
| cinza `#616161` sobre branco | 6,19 | ok |
| verde `#2e7d32` sobre branco | 5,13 | ok |
| `#1b5e20` sobre `#e8f5e9` | 7,00 | ok |

Um número desses no diagnóstico vale mais que dez adjetivos: "o CTA principal
está em 1,97:1" é fato verificável e fecha a discussão de gosto.

## Escolher UM estilo

A skill `awesome-design-md` (repo `armando-hermes-skills/entrega/`) lista 66
estilos; consultar o arquivo do estilo escolhido, nunca o mapa inteiro:

```bash
curl -s https://raw.githubusercontent.com/bergside/awesome-design-skills/main/skills/<estilo>/SKILL.md
```

Usar **um** estilo e declarar os tokens como CSS variables antes de escrever
componente. Para o portal do professor o encaixe é **clean**: uma cor de
destaque, muito branco, hierarquia por peso tipográfico, borda 1 px em vez de
sombra, grade de 8 px.

Regras de composição que valem para qualquer um dos estilos:

- **Emoji não é ícone de interface.** 🛰️ ✨ 📚 mudam de desenho em cada sistema,
  não têm peso consistente e envelhecem a tela. Ícone em SVG inline, sem
  dependência nova no bundle.
- **Não repetir a marca.** Nome na navbar e título do hero iguais gastam a
  primeira dobra com a mesma informação.
- **Grade fixa de 4 com 7 itens** deixa buraco morto na segunda linha. Grade de
  3 × N para o que existe, e o que ainda não existe sai da grade — vira uma
  linha "a caminho", que é honesta e não ocupa card.
- **Alturas iguais por linha** (o card que estica sozinho quebra o ritmo).

## Textos

Revisar com a skill `humanizer` e **não** mexer no vocabulário institucional:
componente curricular, habilidade, sequência didática, nome da escola. Copy do
hero descreve o que o professor ganha ("sai com a sequência pronta para
imprimir"), não a missão do projeto ("sistemas inteligentes que unem pedagogia e
tecnologia").

## Gates de entrega (addy-osmani-skills)

Do `frontend-ui-engineering` + `accessibility-engineering`, aplicados ao plano e
não depois:

1. contraste AA em **todo** par texto/fundo (tabela acima já calculada);
2. foco visível e navegação por teclado;
3. alvo de toque ≥ 44 px;
4. `prefers-reduced-motion` respeitado;
5. estados vazio / carregando / erro em todo card que puxa dado;
6. sem dependência nova (medir o bundle antes e depois);
7. rollback definido antes do deploy.

## Formato do plano que recebe "aprovado"

Nesta ordem, e curto:

1. **Diagnóstico com número** (contraste medido + 3–5 defeitos visuais concretos);
2. **Direção**: um estilo + tabela de tokens (de → para);
3. **Mudanças por bloco** (navbar, hero, grade, rodapé), com medida;
4. **Copy antes/depois** das frases que mudam;
5. **Gates** que serão verificados;
6. **Escopo de arquivos** e o que NÃO muda (`App.tsx`, backend, rotas);
7. **Rollback** em uma linha.

Fechar com **uma pergunta de aprovação** (levar assim para o OpenCode ou ajustar
cor/quantidade de cards/tom). Plano sem pergunta explícita vira execução por
suposição — e redesenho de tela é o tipo de mudança que o Armando quer conferir
antes de qualquer deploy.
