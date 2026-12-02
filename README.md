# Armando Hermes Skills

Coleção de skills para o Hermes Agent, organizadas em quatro categorias por função
dentro do fluxo de trabalho.

## Categorias e skills

### comportamento — como o agente pensa e age
- **karpathy-rules** — código simples, diffs pequenos e revisáveis; sem abstração prematura.
- **superpowers** — brainstorm → plano → TDD → execução paralela → review.

### custo — economia de tokens e de contexto
- **caveman** — respostas telegráficas, zero filler, precisão técnica intacta.
- **defuddle** — extração de páginas web em Markdown limpo, sem ruído de layout.

### alcance — ir além do shell local
- **agent-reach** — APIs, contas conectadas e ferramentas sob demanda, com consentimento.
- **browser-use** — navegador real para páginas com JS, login e múltiplos cliques.

### entrega — qualidade do que sai
- **addy-osmani-skills** — performance medida, acessibilidade real e gates de review.
- **awesome-design-md** — catálogo de sistemas de design em Markdown (tokens e componentes).
- **marketing-skills** — posicionamento, proposta de valor, prova e CTA por canal.
- **humanizer** — reescreve texto com cara de IA para voz humana, sem perder conteúdo
  (upstream `blader/humanizer` v4.0.0, com regras de uso no LabMaker no fim).
- **obsidian-skills** — pacote `obsidianmd/obsidian-skills` (MIT): `obsidian-markdown`,
  `obsidian-bases` e `json-canvas` ativos; `obsidian-cli`, `obsidian-headless` e `knap`
  arquivados por exigirem app desktop, conta Sync e CLI externa.

## Estrutura

```
<categoria>/<nome-da-skill>/SKILL.md
```

Cada `SKILL.md` tem frontmatter YAML com `name` e `description`, seguido das
regras e checklists da skill.

## Fontes upstream

Conteúdo derivado dos repositórios oficiais, consultado sob demanda:

- karpathy-rules — `whitesmell/karpathy-skills`
- superpowers — `obra/superpowers` (fluxos `systematic-debugging` e `requesting-code-review`)
- caveman — `JuliusBrussee/caveman`
- humanizer — `blader/humanizer` (v4.0.0)
- obsidian-markdown / obsidian-bases / json-canvas — `obsidianmd/obsidian-skills`
- defuddle — `joeseesun/defuddle-skill`
- agent-reach — `Panniantong/Agent-Reach`
- addy-osmani-skills — `addyosmani/agent-skills`
- awesome-design-md — `bergside/awesome-design-skills`
- marketing-skills — `coreyhaines31/marketingskills`
- browser-use — skill local (referências `browser-use/browser-use` e Playwright)

## Uso

Copie a pasta da skill desejada para `~/.hermes/skills/` e ela passa a ser
carregada pelo agente.
