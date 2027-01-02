# Skills do Armando

Procedimentos que o Hermes carrega quando a tarefa pede. O repo é a **fonte**;
o perfil (`~/.hermes/skills`) recebe **symlink** — nunca cópia editável.

## Regra de ouro

Editar aqui, nunca no perfil. Duas cópias editáveis viram duas verdades: em
03/12/2026 `agent-reach`, `browser-use` e `labmaker-artefato` divergiram assim.

```bash
bash scripts/verificar-coerencia.sh   # falha se houver cópia editável no perfil
```

## Categorias

### `core/` — arquitetura obrigatória da VPS
- **arquitetura-padrao-vps** — padrão de custo, segurança e entrega para scripts, crons e perfis na VPS.

### `jev/` — triagem e roteamento local
- **jev-triagem-lote** — triagem e classificação em lote (Jev + `executor_free`) com `--dry-run` padrão.

### `labmaker/` — o projeto
- **labmaker-sd** — gerar e auditar a SD: percurso, quatro fases, 3MP, rubrica, 45 min.
- **labmaker-artefato** — o contrato do objeto: tipo, nome, partes, materiais.
- **maker-blueprint** — desenho técnico da prancha de montagem.
- **prancha-maker** — prancha no padrão do laboratório.
- **labmaker-portal-ui** — tela do portal: paleta, contraste, celular.
- **labmaker-ops** — status do VPS, só leitura.
- **roteamento-de-modelos** — escolha de modelo por tarefa, Jev e proxy `freellmapi` (`executor_free`).
- **vault-labmaker** — decisões, fontes e pedagogia no Obsidian.
- **desenho-por-contrato** — desenho gerado a partir de spec em JSON/YAML.

### `custo/` — economia de tokens e contexto
- **caveman** — resposta telegráfica, zero filler, fato técnico intacto. Ligada por padrão nesta frente.
- **defuddle** — página web em Markdown limpo, sem ruído de layout.
- **codebase-memory** — grafo do backend: localizar símbolo/impacto antes de ler o arquivo.
- **ai-cost-latency** — custo e latência de inferência: TTFT/TPOT, cache de prefixo/KV, cascata de modelos, batching, streaming, poda de contexto e saída.

### `ai-engineering/` — construir e avaliar sistemas com LLM (Chip Huyen)
- **ai-evals** — medir qualidade: golden dataset, métricas exatas vs semânticas, LLM-as-a-judge calibrado, eval em CI, erro por fatia.
- **ai-rag-context** — retrieval e contexto: chunking, híbrido BM25+vetorial, reranking, query rewriting, citações/grounding, recall@k e faithfulness.
- **ai-guardrails** — I/O de LLM: separar dado de instrução, injection/jailbreak, PII/segredos, schema validation, retry/fallback, circuit breaker.
- **ai-monitoring-rollout** — monitoramento e rollout em produção: data/concept drift (incl. troca silenciosa de provedor), shadow deployment, canary e métricas proxy.

### `comportamento/` — como o agente pensa e age
- **karpathy-rules** — código simples, diff pequeno, sem abstração prematura.
- **superpowers** — fluxo disciplinado de debug, TDD e review.
- **arquivos-de-producao** — uso de arquivos reais de produção em testes.
- **opencode** — delegação multi-arquivo headless via OpenCode CLI.
- **biblioteca-de-skills** — repo é a fonte, perfil é montagem por symlink; roteamento por `description`, `SKILLS.lock`, provisionamento de perfil.

### `alcance/` — ler plataformas e páginas com JS
- **agent-reach** — mapa read-only de plataformas sociais.
- **browser-use** — página que precisa de JS, login ou clique.

### `entrega/` — produção de material
- **humanizer** — reescrever texto com voz humana, sem perder conteúdo.
- **obsidian-skills/** — `obsidian-markdown`, `json-canvas`, `obsidian-bases`, `knap` (`obsidian-cli` e `obsidian-headless` não instaladas no perfil — sem app/binário na VPS)
- **marketing-skills** — 53 skills de copy, CRO, SEO e growth (sob demanda).
- **addy-osmani-skills** — 26 skills de engenharia e gates de entrega web (sob demanda).
- **awesome-design-md** — 66 estilos de DESIGN.md para UI (sob demanda).

### `saude/` — projeto Saúde (perfil `saude`)
- **saude-cotacao** — cotações de farmácias, labs e clínicas via WhatsApp (`127.0.0.1:8787`).

Repo é biblioteca, instalação é recorte: skill não instalada não é erro.


## Roteamento — quando o agente carrega a skill sozinho

A `description` é o gatilho, não o corpo. O Hermes injeta nome + descrição de
toda skill instalada em cada turno e o agente decide o que carregar a partir
disso. Consequências práticas:

1. **Skill fora do perfil é invisível.** O agente não sabe que ela existe e não
   vai pedir para instalar no meio da tarefa. Por isso 46 das 49 do repo
   estão instaladas no perfil `default` (`saude-cotacao` fica no perfil `saude`;
   `obsidian-cli` e `obsidian-headless` ficam de fora por falta de app/binário) —
   as que "ficaram de fora" ficaram de fora duas vezes: do perfil e da minha memória.
2. **A descrição descreve o MOMENTO, não o assunto.** "Use when the user asks to
   apply a Knap template" aciona. "Knap CLI" não aciona, porque descreve tema.
3. **Corpo custa só quando é lido.** 114 skills instaladas no perfil `default`
   custam 114 linhas de descrição por turno; os corpos só entram quando o agente
   chama `skill_view`. Carregar tudo por garantia é o desperdício caro.

Mapa rápido de gatilho:

| O que o professor pede | Skill que entra |
|---|---|
| gerar/auditar SD, fases, 3MP, rubrica | `labmaker-sd` |
| tipo/nome/partes/materiais do artefato | `labmaker-artefato` |
| desenho técnico / prancha de montagem | `maker-blueprint`, `prancha-maker` |
| tela do portal, paleta, contraste | `labmaker-portal-ui` |
| VPS, containers, deploy | `labmaker-ops` |
| novo script, cron ou perfil na VPS | `arquitetura-padrao-vps` |
| triagem em lote no vault ou pesquisa | `jev-triagem-lote` |
| escolha de modelo, `executor_free`, custo | `roteamento-de-modelos` |
| decisões, fontes, pedagogia no Obsidian | `vault-labmaker`, `obsidian-markdown` |
| nota/quadro/atributos no vault | `obsidian-cli`, `obsidian-bases`, `json-canvas`, `knap` |
| ler página web / documentação | `defuddle`, `browser-use`, `agent-reach` |
| achar função/rota/impacto no backend | `codebase-memory` |
| resposta longa demais / custo | `caveman`, `ai-cost-latency` |
| avaliar qualidade, montar eval, juiz LLM | `ai-evals` |
| RAG, chunking, retrieval, citações | `ai-rag-context` |
| prompt injection, PII, schema de saída de LLM | `ai-guardrails` |
| deploy de modelo/prompt, canário, shadow, drift | `ai-monitoring-rollout` |
| editar/instalar/auditar skill, symlink do perfil | `biblioteca-de-skills` |
| debug, code review, TDD | `systematic-debugging`, `requesting-code-review`, `test-driven-development`, `superpowers` |
| UI/design, landing, infográfico | `awesome-design-md`, `addy-osmani-skills`, `claude-design` |
| texto/copy, divulgação | `humanizer`, `marketing-skills` |

## Formato

```
<categoria>/<nome-da-skill>/SKILL.md
```

Frontmatter YAML com `name` (igual ao nome da pasta), `description` de até 60
caracteres no formato "Use when <gatilho>. <comportamento>.", `version`,
`tags` e `metadata.hermes.related_skills`. Corpo com `## When to Use`, o
procedimento e `## Pitfalls`. Referências grandes vão em `references/`.

## Instalar / atualizar

```bash
ln -s /home/armando/armando-hermes-skills/labmaker/labmaker-sd ~/.hermes/skills/labmaker/labmaker-sd
```

O agrupamento do perfil é do Hermes (ex.: `note-taking/`), a taxonomia do repo é
nossa (ex.: `entrega/obsidian-skills/`) — o symlink cruza os dois sem problema.
