---
name: biblioteca-de-skills
description: "Use when editando, instalando ou auditando skills."
version: 1.0.0
author: Hermes Agent
license: MIT
tags: [skills, biblioteca, repo, symlink, roteamento, custo]
metadata:
  hermes:
    tags: [skills, biblioteca, repo, symlink, roteamento, custo]
    related_skills: [hermes-agent, caveman]
---

# Biblioteca de skills — repo é a fonte, perfil é montagem

## When to Use

- Vou criar, editar, instalar ou auditar skill neste perfil.
- Aparecer deriva entre o repo `/home/armando/armando-hermes-skills` e o que o
  agente carrega.
- Preciso decidir se uma skill deve existir, onde mora e quando o agente a carrega.

## A regra de ouro

**Uma fonte só: o repo. O perfil recebe symlink, nunca cópia editável.**

Duas cópias editáveis viram duas verdades e ninguém sincroniza — foi assim que
`agent-reach`, `browser-use` e `labmaker-artefato` divergiram. O sintoma é sempre
o mesmo: a versão que o agente carrega é mais velha que a que foi escrita, e o
comportamento não muda depois da correção.

```bash
bash scripts/verificar-coerencia.sh   # falha se houver cópia editável no perfil
```

O script também confere se o `name` do frontmatter bate com a pasta.

## Formato preferido da skill (usuário)

**`SKILL.md` enxuto com checklist prático acionável; a teoria/frameworks extensos
vão para `references/`.** O corpo é o que o agente lê para AGIR — passos, decisões,
pitfalls. Fundamento teórico, tabelas de framework, listas longas de parâmetros e
notas de domínio moram em `references/<topico>.md` e só entram quando a tarefa
precisa daquele detalhe. SKILL.md que vira ensaio queima contexto em toda sessão
que o carrega; o corte certo é "o que fazer" no corpo, "por que/variações" na
referência.

## A abrangência define a categoria

Categoria é escopo, não assunto. Skill que vale **além** do LabMaker (ex.:
otimização de custo/latência de inferência) vai para uma categoria geral
(`custo/`, `alcance/`, `ai-engineering/`), nunca para `labmaker/` — senão nasce
presa a um projeto e some do radar dos outros perfis. Pergunte "onde mais isso
vale?" antes de escolher a pasta.

## Taxonomia do repo ≠ agrupamento do perfil

O repo tem a curadoria (`alcance/`, `comportamento/`, `custo/`, `entrega/`,
`labmaker/`). O perfil agrupa como o Hermes exibe (`note-taking/`, `labmaker/`).
Não são a mesma coisa e não precisam ser: o symlink cruza os dois. Casar por
**nome em qualquer profundidade**, nunca por caminho.

## Roteamento — a `description` é o gatilho

O agente vê nome + descrição de toda skill instalada em cada turno. É isso que
faz ele carregar a certa sem o usuário pedir. Três consequências:

1. **Skill fora do perfil é invisível.** O agente não sabe que existe e não vai
   pedir instalação no meio da tarefa. Skill útil fora do perfil fica fora duas
   vezes.
2. **A descrição descreve o MOMENTO, não o assunto.** "Use when the user asks to
   apply a Knap template" aciona; "Knap CLI" não aciona.
3. **Corpo custa só quando é lido.** N skills instaladas custam N linhas de
   descrição por turno; os corpos só entram no `skill_view`. Carregar tudo "por
   garantia" é o desperdício caro — o barato é instalar todas e ler sob demanda.

## Antes de escrever skill nova

- **O assunto já tem casa?** Preferir patch na skill existente a criar uma skill
  por sessão. Skill com dezenas de references de um caso só é o formato de falha.
- **Nome no nível da classe**, não do incidente: `labmaker-sd`, não
  `fix-validacao-pontos-1003`.
- **O que o ambiente já ensina** (schema de ferramenta, AGENTS.md do repo) não se
  repete na skill. Skill carrega workflow e pitfall.
- Depth só quando é preciso às vezes: `references/<topico>.md` topical, nunca
  `references/<data>-<incidente>.md`.

## Pitfalls que custam tempo

- **Symlink quebra o `skill_manage`, não o `skill_view`.** Depois que o perfil vira
  symlink para o repo, `skill_view` e `skills_list` continuam lendo normalmente,
  mas `skill_manage` responde `Skill 'X' not found in active profile` — ele só
  resolve diretório que pertence ao perfil. Não insistir nem recriar a skill com
  outro nome: editar o `SKILL.md` (e os `references/`) **direto no repo** com as
  ferramentas de arquivo, e reconferir com `verificar-coerencia.sh`. Consequência
  prática: numa passada em que só há ferramenta de skill disponível, toda skill
  symlinkada é **impossível de atualizar** — nesse caso a lição tem de ir para o
  repo por outro caminho, ou fica perdida.
- **Converteu o perfil para symlink e esqueceu o nome no frontmatter** — o
  verificador pega, mas só se rodar antes do push.
- **Instalar "tudo" num loop re-instala o que já existe em outra categoria.** O
  teste `[ -e "$PERFIL/$n" ]` segue symlink e mira a categoria errada
  (`entrega/` vs `labmaker/`), então a segunda cópia nasce e o carregamento passa
  a recusar com `Ambiguous skill name`. Instalar **pelo nome, em qualquer
  profundidade**, e rodar o verificador depois — ele tem de acusar duplicata por
  nome, não só symlink quebrado.
- **`find -type d` não enxerga symlink.** Perfil montado por symlink exige
  `\( -type d -o -type l \)`; sem isso a auditoria relata "não instalada" para
  skill que está instalada e mente a favor do erro.
- **Symlink de perfil secundário apontando para outro perfil cria dependência frágil.** Reorganizar categorias no `default` quebra `saude`/`research`; toda skill própria deve apontar para o repo, nunca para `~/.hermes/skills/<categoria>/`.
- **Atualizar `SKILLS.lock` no mesmo commit que edita `SKILL.md` e rodar o verificador no cron.** Sem checagem periódica de hashes, duplicatas e perfis secundários, a deriva só aparece quando o usuário pede auditoria manual.
- **O lock tem de ser o ÚLTIMO passo que escreve arquivo na passada.** O hash é calculado sobre o conteúdo do `SKILL.md` no instante da geração; qualquer edição de skill depois disso (mesmo segundos depois, em turno seguinte) deixa a linha stale e o verificador acusa deriva falsa (`SAUDE: ... N falha(s)` num skill que ninguém quebrou). Ordem correta: editar todas as skills → regenerar/recasar o lock → rodar `bash scripts/verificar-saude.sh` e confirmar **0 falhas** antes do commit. Se o verificador acusar poucas linhas de hash divergente, recase **só** essas entradas — script que casa pela col. 0 (nome) e troca a col. 4 por `sha256sum <skill>/SKILL.md | cut -c1-12` — e rode o verificador de novo; não regenerar tudo por causa de uma linha.
- **Verificador antes do commit é `scripts/verificar-saude.sh` (gate de falhas/avisos), não só o `verificar-coerencia.sh`.** O de coerência pega cópia editável no perfil e nome divergente do frontmatter; o de saúde pega hash stale do lock e contagens por perfil. Rodar os dois no fim da passada.

## Provisionar skills num perfil novo (2º perfil)

Cada perfil tem o **próprio** `~/.hermes/profiles/<nome>/skills/` e **não herda**
as skills do perfil principal — pasta vazia significa zero skills (foi o que
deixou o perfil `saude` sem nada). Provisionar é montar symlinks **por skill**:

```bash
SD=~/.hermes/profiles/<nome>/skills
ln -sfn ~/armando-hermes-skills/custo/defuddle  "$SD/defuddle"     # skill do repo
ln -sfn ~/.hermes/skills/jev/jev-search         "$SD/jev-search"   # skill builtin
```

- **Skill do repo** (`alcance/`, `custo/`, `comportamento/`, `labmaker/`...) →
  symlink para o repo. **Skill builtin** (`jev/`, `web/`, `research/`,
  `productivity/`...) → symlink para a cópia do perfil principal em
  `~/.hermes/skills/<categoria>/<nome>`.
- **Nunca** symlinkar a pasta inteira para dentro dela mesma
  (`$SD/skills -> ~/.hermes/skills`): o loader entra recursivamente e lista o
  acervo inteiro como se fosse do perfil — parece que funcionou e não é.
- **Verificar com `hermes -p <nome> skills list`**, nunca com `skills_list` (que
  lê o perfil ativo e é isolado). Conferir os nomes e o total.
- **Toolsets também são por perfil**: `hermes -p <nome> tools list` — `web`,
  `browser`, `vision` precisam estar ligados, senão skill de pesquisa não resolve.
- **Modelo e conduta por perfil**: `hermes -p <nome> config set model.default ...`
  (nunca editar `config.yaml` à mão) e `SOUL.md` próprio.
- O gateway é um **multiplexer único** (perfil default) que serve todos os perfis:
  skills e modelo valem na sessão nova, mas `auxiliary` só no restart.
- Teste ponta-a-ponta: `hermes -p <nome> chat -q "<tarefa real>"`.

## Checklist ao mover ou adicionar skill no repo

1. **Mover para `<categoria>/<nome>/` no repo** e criar symlink apenas no(s) perfil(is) onde a skill deve estar ativa (skill exclusiva de um perfil, ex.: `saude/`, recebe symlink só lá — não poluir o perfil `default`).
2. **Reconciliar o `SKILLS.lock` varrendo o disco — não editando linha a linha.**
   O lock é derivado do disco, então a atualização é um script, não uma edição
   manual: percorrer o repo (ignorando `.git` e `node_modules`), recalcular
   `sha256[:12]` de cada `SKILL.md`, **remover** entrada órfã (skill deletada) e
   **adicionar** a ausente, no mesmo formato tabulado:
   `<nome>	<tipo>	<categoria>/<nome>	<versão>	<sha256(12)>	<origem>`.
   A checagem manual de uma skill só (`sha256sum <categoria>/<nome>/SKILL.md | cut -c1-12`)
   serve para conferir um valor, não para manter o lock — ela esquece sempre um
   dos dois lados e a auditoria passa a acusar deriva inexistente enquanto
   esconde a real. Terminar conferindo o total de skills do lock contra o número
   de `SKILL.md` no disco.
3. **Atualizar `README.md`** com a nova entrada na categoria correspondente e as contagens reais (repo vs. perfil `default` vs. outros perfis).
4. **Rodar `bash scripts/verificar-coerencia.sh`** antes de qualquer commit.
5. **Stagear apenas os arquivos da tarefa atual** (`git add <caminho>`), nunca `git add -A` — o repo costuma ter skills untracked ou edições paralelas em andamento, e `-A` mistura tudo num commit com mensagem enganosa.
6. **Push no repo `armando-hermes-skills`:** `~/.ssh/config` aponta `github.com` para outra deploy key por padrão; passe `GIT_SSH_COMMAND="ssh -i ~/.ssh/armando_hermes_skills -o IdentitiesOnly=yes" git push`. Numa passada autônoma disparada por notificação de processo em background (usuário ausente), o gate de comando perigoso barra `git push` e `git branch -D` — não tentar variantes para contornar: deixar tudo **commitado**, anotar os SHAs pendentes no relatório/vault e subir quando houver usuário no chat. **Rodar o `git commit` sozinho num comando e o `git push` à parte** — nunca encadear `git add && git commit && git push` num único comando: o gate bloqueia a cadeia inteira (`exit -1`) e o commit se perde junto, exigindo repetir tudo. O `git commit` isolado passa normalmente; para liberar o automático, `approvals.unattended_mode: approve` em `config.yaml`.
7. **CLIs externas (ex.: `obsidian-cli`, `obsidian-headless`):** só instalar no perfil se o binário/app existir e não houver alternativa nativa local melhor (em VPS headless com vault local no disco, leitura/edição direta de arquivos dispensa `obsidian-cli` e `obsidian-headless`).

## Relato do fechamento — linguagem simples, sem despejo técnico

Armando é pedagogo, não técnico: o fechamento de uma passada no repo se relata em
**linguagem comum, numerada e curta**.

- O relato responde **o que está alterado, o que ainda falta e o que precisa de
  decisão dele**. Nada de diff, árvore de arquivos, `wc -l`, hash do lock ou
  lista de nomes de skill em bloco — isso vai para a nota do vault e para a
  mensagem do commit.
- Nome de arquivo só quando é o arquivo que ele vai abrir. Antes do nome técnico,
  a frase em português: "falta criar um guia sobre monitorar IA em produção".
- Pendência de aprovação vira `clarify` com 2–3 opções concretas (executar agora /
  só commitar o que já está / parar), nunca convite "se quiser" nem pergunta aberta.
- Se ele disser que não entendeu, **não repetir o relato técnico**: uma linha
  assumindo que o texto anterior saiu confuso, um recapitulado numerado de até 5
  itens simples e a pergunta de permissão para seguir.

## Referência

- Repo: `/home/armando/armando-hermes-skills` (`README.md` com o mapa de gatilho,
  `SKILLS.lock` com o inventário, `scripts/verificar-coerencia.sh`).
