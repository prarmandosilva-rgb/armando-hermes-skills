---
name: awesome-design-md
description: Use when building UI. Catalog of design systems in markdown.
---

# Awesome Design MD

Catálogo de sistemas de design descritos em Markdown para gerar interfaces
coerentes: tokens, tipografia, espaçamento, componentes e tom.

## Anatomia de uma entrada

```markdown
# Nome do Sistema
- **Referência:** <url>
- **Sensação:** <adjetivos>
- **Cores:** bg / surface / texto / acento / borda (hex)
- **Tipografia:** família, escala, pesos, tracking
- **Espaçamento:** base 4/8 px, raios, sombras
- **Componentes:** botão, input, card, nav, modal
- **Movimento:** duração e easing padrão
```

## Como usar

1. Escolher 1 sistema de referência, não cinco ao mesmo tempo.
2. Extrair os tokens e declará-los como CSS variables antes de escrever componente.
3. Descrever o layout em blocos (header, hero, grid, footer) e só então codar.
4. Copiar o *espírito* (ritmo, contraste, hierarquia) — não clonar marca alheia.
5. Validar consistência: nenhuma cor ou espaçamento fora dos tokens.

## Regras

- Uma decisão visual = um token. Hardcode é dívida.
- Contraste e foco visível são requisitos, não estilo.
- Escuro e claro: se um não foi pensado, o tema está incompleto.
