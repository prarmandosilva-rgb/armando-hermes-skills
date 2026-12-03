---
name: labmaker-portal-ui
description: "Redesenhar e auditar a UI do portal (paleta, contraste)."
version: 1.0.0
author: Hermes Agent
license: MIT
tags: [labmaker, portal, frontend, paleta, contraste, screenshots, redesign]
metadata:
  hermes:
    tags: [labmaker, portal, frontend, paleta, contraste, screenshots]
    category: labmaker
    related_skills: [opencode, maker-blueprint, labmaker-ops]
---

# Portal LabMaker — redesenho, paleta e auditoria visual

## When to Use

- O Armando pede mudança visual no portal (`Home.tsx`, `App.tsx`, `home.css`):
  paleta, hierarquia, cards, hero, cabeçalho, contraste.
- Precisa provar como ficou: screenshots desktop **e** mobile antes de produção.
- Vai delegar a edição ao OpenCode e auditar o resultado.

## Paleta aprovada (não reabrir)

| papel | valor |
|---|---|
| primária | `#1f5c3d` (hover `#164430`) |
| fundo da página | `#F2F6F4` (verde-sálvia) |
| superfície | `#FFFFFF` |
| borda | `#CBD5E1` |
| texto | `#111827` |
| texto secundário | `#4b5563` |
| acentos por área | verde `#1f5c3d` · azul `#2563EB` / `#1d4ed8` · índigo `#4F46E5` · âmbar `#B45309` / `#92400E` |

- **Sem gradiente, sem emoji como ícone.** Ícone é SVG inline
  (`stroke: currentColor`, `stroke-width: 1.5`), exportado de um lugar só e
  importado onde precisa — emoji muda de desenho em cada sistema.
- Dourado `#f9a825` **nunca** como cor de texto nem fundo de botão: dá 1,97:1.
- Tokens em CSS custom properties no wrapper da tela; Tailwind, quando a tela é
  do `App.tsx`, usa valor arbitrário (`bg-[#F2F6F4]`, `border-t-[3px]`).

## Procedimento

1. **Medir contraste antes de propor cor.** Calcular a razão WCAG dos pares
   texto/fundo (4,5:1 texto normal, 3:1 texto grande e limite de componente).
   Levar o número para a proposta — "o CTA atual está em 1,97:1" fecha a
   discussão melhor que "parece apagado".
2. **Escrever a spec com hex exatos e critérios verificáveis** (greps de emoji,
   gradiente, cores proibidas; `tsc`; overflow em 390). É o contrato do OpenCode.
3. **Delegar em rodadas numeradas** (`SPEC.md`, `SPEC2.md`…) pela skill
   `opencode`, sempre em worktree próprio. Edição de `App.tsx` só no componente
   citado: é arquivo de milhares de linhas e compartilhado entre abas.
4. **Auditar o diff e os critérios** — o relatório do agente não é prova.
5. **Empilhar preview e capturar screenshots** (`scripts/preview_frontend.sh`)
   em 1440 e 390×844, com `full_page=True`, e olhar cada imagem.
6. **Merge e deploy só com aprovação explícita**; depois confirmar no ar medindo
   `getComputedStyle`, não só olhando a captura.

## Auditar screenshot (o que já deu falso negativo)

- **Captura sem CSS é falso negativo.** Página crua, ícones gigantes, tudo
  inline: acontece de o Chromium fotografar antes de aplicar o bundle. Antes de
  acusar o código, checar
  `getComputedStyle(document.querySelector('.om-navbar')).backgroundColor` e a
  largura de um ícone; se o CSS está aplicado, a captura é que mentiu — refazer.
- **Botão desabilitado engana a revisão de cor.** Preencher o campo obrigatório
  antes de fotografar, senão o verde sólido aparece como verde lavado
  (`disabled:opacity-50`).
- **`vision_analyze` reduz página inteira.** `full_page` de 1440×5000 chega
  reduzido ao modelo: para conferir detalhe, recortar com `region` ou capturar
  o elemento (`locator(...).screenshot()`), não a página toda.

## Pitfalls de layout

- **Altura fixa + conteúdo que quebra linha = texto fora da faixa.** Navbar de
  `height: 64px` com links quebrando em duas linhas no mobile joga a segunda
  linha para fora do fundo colorido. No breakpoint, `height: auto` +
  `min-height` e o grupo de links em `flex: 1 0 100%`.
- **Cartas sobrepostas cortam texto.** Em leque/baralho, cada carta de trás só
  tem uma faixa visível: limitar cabeçalho e corpo dessa carta à largura da faixa
  (`padding-right`) e permitir quebra de linha. Etiqueta em `white-space: nowrap`
  é a primeira a ser cortada.
- **Conferir sobreposição por coordenada, não a olho.** Comparar
  `getBoundingClientRect()` da coluna de texto com o mínimo `left` das cartas: se
  o leque invade a coluna, o título fica ilegível e a captura parece "só feia".
- **Anel de foco preto do navegador** em campo com Tailwind: adicionar
  `focus:outline-none focus:ring-2 focus:ring-[#1f5c3d]/30` — nunca remover o
  foco, só trocar a cor.
- **`-mx-4` para fundo de página** numa seção dentro de `max-w-*` gera overflow
  lateral; usar um painel com raio e padding em vez de sangrar a margem.

## Deploy

```bash
cd /home/armando/backend
# frontend puro: só a imagem do frontend precisa ser reconstruída
docker compose -f infra/docker-compose.yml --env-file .env build frontend
docker compose -f infra/docker-compose.yml --env-file .env up -d frontend
```

- `--env-file .env` é obrigatório: sem ele o compose falha pedindo
  `POSTGRES_USER`/`POSTGRES_PASSWORD` (as variáveis vivem em `backend/.env`, não
  em `infra/`).
- Mudou só `.tsx`/`.css`? Não recriar a API. Mudou `app/**`? Reconstruir `api`
  também.
- Depois de subir, confirmar no ar: cor computada da navbar, contagem de cards,
  `document.body.scrollWidth` em 390.

## Identificação da SD na tela

- **O número da SD fica visível** na lista de "Minhas SDs" (`#998`, mono, cinza
  discreto antes do título) e no cabeçalho do documento aberto. O Armando usa o
  número para se referir à SD no chat e no suporte; sem ele, referência vira
  "aquela SD de Física". Não esconder atrás de hover.
- O número convive com o **título**, que é o tema pedagógico e continua distinto
  do `produto_final.nome` (o objeto que vira título da prancha). Não trocar um
  pelo outro.
- Ao exibir o id no documento aberto, o estado da SD selecionada precisa carregar
  `id` além de `html`/`titulo`/`serie` — `tsc` acusa `Property 'id' does not exist`
  até o tipo do `useState` e o `setSelecionada` do `abrir()` incluírem o campo.
- **Tela por professor exige o header do professor.** "Minhas SDs" filtra por
  `cf-access-authenticated-user-email`; capturar com a identidade de teste mostra
  a lista da identidade de teste. Para ver a lista do Armando, usar o e-mail dele
  no `extra_http_headers` do contexto Playwright — sem isso a conferência valida
  a tela errada.

## Sinais de que a entrega está no padrão

- `tsc --noEmit` limpo, zero emoji/gradiente no arquivo, cores só as da tabela.
- Login de administrador vê os cards de admin; usuário comum não — testar os
  dois perfis, é o erro que passa despercebido em tela redesenhada.
- **Contorno de componente interativo tem critério próprio: 3:1.** Chip/pílula
  com `border-gray-300` fica em 1,47:1 no branco — invisível. `#9ca3af` dá
  2,54:1 e funciona na prática (forma de pílula + rótulo escuro identificam o
  controle), mas ainda não fecha o critério formal; `#6b7280` (4,0:1) fecha.
  Escolher um dos dois e **dizer ao usuário qual está em uso** — não apresentar
  2,54:1 como acessível.
- **Texto secundário acima de 4,5:1 (por isso `#4b5563`, nunca `gray-400/500` em
  fundo claro).**
