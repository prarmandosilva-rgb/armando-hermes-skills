---
name: defuddle
description: Use when reading web pages. Extract clean markdown, no clutter.
---

# Defuddle

Extração de conteúdo de páginas web para Markdown limpo, descartando navegação,
banners, cookies, rodapés e ruído de layout antes de gastar contexto.

## Procedimento

1. Tente extração simples primeiro (`web_extract`). Se o texto vier cheio de menu
   ou vazio, a página precisa de renderização.
2. Se falhar por JS/403/paywall, use navegador real e leia o DOM já renderizado.
3. Selecione o container de conteúdo (`article`, `main`, `[role=main]`,
   `.post-content`) e ignore `nav`, `header`, `footer`, `aside`, `.cookie`.
4. Converta para Markdown preservando títulos, listas, tabelas e blocos de código.
5. Guarde links absolutos; descarte imagens decorativas.
6. Registre a URL canônica e a data de acesso junto do texto extraído.

## Regras

- Nunca inventar conteúdo que a página não tinha.
- Se o conteúdo for truncado, salvar o texto completo em arquivo e paginar a
  leitura em vez de resumir de memória.
- Diante de paywall, parar e avisar — não contornar por caminho suspeito.

## Saída

```markdown
# Título
> Fonte: <url canônica> — acesso AAAA-MM-DD

<texto>
```
