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

### `labmaker/` — o projeto
- **labmaker-sd** — gerar e auditar a SD: percurso, quatro fases, 3MP, rubrica, 45 min.
- **labmaker-artefato** — o contrato do objeto: tipo, nome, partes, materiais.
- **maker-blueprint** — desenho técnico da prancha de montagem.
- **prancha-maker** — prancha no padrão do laboratório.
- **labmaker-portal-ui** — tela do portal: paleta, contraste, celular.
- **labmaker-ops** — status do VPS, só leitura.
- **vault-labmaker** — decisões, fontes e pedagogia no Obsidian.

### `custo/` — economia de tokens e contexto
- **caveman** — resposta telegráfica, zero filler, fato técnico intacto. Ligada por padrão nesta frente.
- **defuddle** — página web em Markdown limpo, sem ruído de layout.

### `comportamento/` — como o agente pensa e age
- **karpathy-rules** — código simples, diff pequeno, sem abstração prematura.
- **superpowers** — (não instalada)

### `alcance/` — ler plataformas e páginas com JS
- **agent-reach** — mapa read-only de plataformas sociais.
- **browser-use** — página que precisa de JS, login ou clique.

### `entrega/` — produção de material
- **humanizer** — reescrever texto com voz humana, sem perder conteúdo.
- **obsidian-skills/** — `obsidian-markdown`, `json-canvas`, `obsidian-bases`, `obsidian-cli`, `obsidian-headless`, `knap`
- **marketing-skills**, **addy-osmani-skills**, **awesome-design-md** — (não instaladas)

Repo é biblioteca, instalação é recorte: skill não instalada não é erro.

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
