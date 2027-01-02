---
name: vault-labmaker
description: "Look up or save LabMaker decisions, sources, pedagogy."
version: 1.0.0
author: Hermes Agent
license: MIT
tags: [labmaker, obsidian, vault, memoria, decisao]
metadata:
  hermes:
    tags: [labmaker, obsidian, vault, memoria, decisao]
    related_skills: [obsidian, labmaker-ops, arquitetura-padrao-vps]
---

# Vault do LabMaker (Obsidian + pgvector)

## When to Use

- O Armando pergunta "como decidimos X?" ou você está prestes a propor mudar algo pedagógico.
- Uma decisão nova foi tomada e precisa sobreviver a esta sessão.
- Chegou uma fonte oficial (BNCC, parecer, documento do NTE) que será citada várias vezes.

O vault em `/home/armando/vault-labmaker` é o **conhecimento do projeto**: decisões com motivo,
fontes oficiais, pedagogia por componente, operação. Fica indexado no Postgres (`lab.vault_nota`,
`lab.vault_trecho`) com o mesmo embedder da BNCC (MiniLM multilíngue, 384d).

## Divisão de responsabilidade (não misture)

| Conteúdo | Lugar |
|---|---|
| Procedimento (como fazer deploy, como rodar gate) | **skill** |
| Quem é o Armando, preferências estáveis | **memória** |
| Decisão com motivo, fonte oficial, pedagogia | **vault** |
| Estado atual do código, testes, containers | repositório / `MEMORY.md` |

Nota duplicada cria contradição. Se a informação já está numa skill ou no `MEMORY.md`, não copie
para o vault — linke o conceito, não o texto.

## Consultar antes de perguntar

Antes de perguntar ao Armando "como a gente decidiu X?" ou de propor mudar algo pedagógico,
**comece pelo índice**, que é barato: `~/vault-labmaker/00-INDEX.md` lista todas as notas por pasta
com `status`, data e um resumo de uma linha. Leia o índice primeiro; só abra a nota inteira (ou use
a busca semântica abaixo) se a linha do índice não bastar.

O `00-INDEX.md` é **gerado automaticamente** por `~/labmaker/vault/gerar_index.py` e disparado por
`indexar.sh` (cron diário) e pelo servidor MCP `pesquisas-vault` a cada gravação — você não o edita
à mão. Se criar/atualizar nota fora desses fluxos, rode `python3 ~/labmaker/vault/gerar_index.py`
para o índice não ficar defasado.

```bash
/home/armando/labmaker/vault/buscar.sh "por que a ficha de frequência saiu" --k 3
```

A busca é híbrida (semântica + full-text em português, fundidas por RRF): funciona com sinônimo e
com palavra exata. Filtre por tipo quando souber: `--tipo decisao|fonte|componente|operacao|moc`.

### Localizar quando uma frente foi fechada

Quando o Armando pergunta "isso já foi fechado? quando foi?", a resposta tem uma casa só e se
confere em dois lugares — nunca responda de memória:

1. **A nota de operação, não o `git log` sozinho.** `search_files(<termo do assunto>, path="~/vault-labmaker")`
   acha o registro; os fechamentos de frente vivem em `40-operacao/<sistema>*.md`, em **seções
   datadas** (`## Etapa N — ... (AAAA-MM-DD)`), com o que passou em qual suíte e o commit.
2. **`git log` do repo confirma a data:** `git -C <repo> log --date=short --format="%h %ad %s" -20`
   (na VPS, via `ssh labmaker-hst`). A mensagem de commit carrega a data que fecha a questão.

**Pitfall: as seções datadas do corpo são a fonte; o rodapé "Próximos passos" pode estar stale.**
O rodapé só é reescrito quando alguém lembra — é comum ele ainda listar como pendente algo que uma
seção datada acima já marcou concluído. Se o rodapé contradiz o corpo, vale o corpo; e sinalize ao
Armando que o rodapé está defasado (e ofereça reescrevê-lo) em vez de repetir a pendência velha.

## Escrever uma nota

**Gatilho obrigatório:** sempre que uma decisão de arquitetura, pedagogia ou modelo for fechada com o Armando no chat, gravar/atualizar a nota no vault e rodar `indexar.sh` **na mesma entrega**, antes de passar para o próximo assunto ou fazer `handoff`.

Só depois de uma decisão nova ou de uma fonte nova — não a cada conversa.

1. Escolha a pasta pelo tipo: `10-fontes`, `20-decisoes`, `30-componentes`, `40-operacao`, `50-pesquisas` (saída de pesquisa não verificada, sempre `confiavel: false`), `00-inbox`.
2. Título em **frase** (`Ficha de frequência sai do documento de apoio`), não em categoria.
3. Frontmatter: `titulo`, `tipo`, `status`, `atualizado_em`, `resumo`, `tags`; notas que citam fonte
também levam `fonte` (sem fonte, uma nota de fonte não vale). O `gerar_index.py` tem **fallback**
para notas antigas sem frontmatter (deriva status/data do mtime e o resumo do 1º parágrafo) — não
precisa reescrever as notas velhas só para o índice funcionar.
4. Registre o **porquê**, não só o quê. Decisão sem motivo vira capricho na próxima sessão.
5. Linke com `[[Outra nota]]` e acrescente a nota no MOC `LabMaker.md` quando for estrutural.
6. Reindexe: `/home/armando/labmaker/vault/indexar.sh` (só o que mudou é re-vetorizado) ou,
se o embedder/banco não estiver disponível, `python3 ~/labmaker/vault/gerar_index.py` (atualiza só o `00-INDEX.md`). Depois **confirme** que a nota nova entrou no índice: `grep -n "<slug>" ~/vault-labmaker/00-INDEX.md` — índice defasado é o mesmo que nota invisível na busca.

**Decisão que muda se EDITA na nota existente, não gera nota nova.** Quando o Armando revisa algo
já decidido (ex.: documento que sai de um lugar e vira documento próprio), reescreva o corpo da
nota, mantenha o slug e acrescente a data da revisão dentro do texto. Duas notas vivas sobre a
mesma decisão com conteúdos diferentes é o pior resultado possível: a busca devolve as duas e a
mais antiga tem a mesma autoridade da nova.

## Handoffs de pesquisa e o MOC de `50-pesquisas`

O perfil *research* não edita o vault direto: ele **grava um handoff** em `50-pesquisas/`
(`tipo: proposta-handoff`, `origem: hermes-research`, `confiavel: false`) com as seções
Objetivo / Recomendação / Tradeoffs / Próximo passo. O status de chegada é
**`aguardando-orquestrador`**. O Orquestrador (você) é quem **executa** o handoff: aplica a mudança
proposta e **fecha** o handoff no mesmo commit, trocando `status:` para **`resolvido`** e
acrescentando `resolvido_em: <AAAA-MM-DD>`. Handoff sem fechar fica parecendo pendência viva na
busca e nos índices.

O `README.md` de `50-pesquisas/` é o **MOC** da pasta e carrega **uma lista única** de notas, em
`[[wikilinks]]`, cobrindo **todos** os `.md` da pasta (inclusive os handoffs já fechados). Não
confie na contagem que um handoff cita: ele conta as notas que existiam na hora da escrita. Reconte
(`ls -1 50-pesquisas/*.md | wc -l`) e escreva **o README incluído** — o próprio MOC é uma das notas.

**Pitfall: `anexar_pesquisa` (append) duplica a lista do MOC.** Se a escrita do research cai em
append em vez de sobrescrever, o MOC fica com a lista antiga **e** a nova, e não se sabe qual é a
canônica. O MOC é sempre **sobrescrito** (lista única), preservando o frontmatter, a seção
`Convenção` e o `pesquisas.base` — nunca anexado. A via do Orquestrador para sobrescrever é
`write_file` direto no caminho do vault (não passa pela trava do MCP); a trava
`confirmação de sobrescrita` do `pesquisas-vault` protege a escrita do perfil research, mas um
harness estrito pode recusar esse campo quando ele não está declarado no schema da tool
(`additionalProperties`) — por isso o research "não consegue" sobrescrever e cai no append. Antes
de tratar como bug do vault, confira o schema da tool; a limpeza é uma sobrescrita limpa do
Orquestrador.

## Pitfalls

- **O servidor MCP `pesquisas-vault` é a via de escrita no vault e regenera o `00-INDEX.md` sozinho**
(`~/armando-hermes-skills/scripts/mcp_pesquisas_vault.py`, puro stdlib). Ao subir o `SERVER_VERSION`,
atualize também a asserção de versão em `test_mcp_pesquisas_vault.py` — o teste de handshake só
compara a string e falha com a suíte "1/10 vermelho" por um número desatualizado, não por bug real.
Mantenha as travas de segurança (`O_NOFOLLOW`, bloqueio de traversal/symlink, confirmação de
sobrescrita) intactas em qualquer edição.
- **`--force` é necessário quando muda o chunking**, não quando muda o texto. O índice compara hash:
texto novo é reindexado sozinho; mudança no script de chunking não.
- **Wrapper de shell tem de repassar `"$@"`.** O `indexar.sh` terminava em
`python .../indexar.py /vault` e engolia a flag: `indexar.sh --force` respondia `inalteradas: N` e
nada era reindexado, o que parece "flag sem efeito" e é argumento perdido. Confirme pelo contador
(`total_trechos` tem de mudar quando o chunking muda), não pela ausência de erro.
- **Busca semântica sozinha devolve índice genérico no topo.** Se `README`/MOC aparece em primeiro
para toda pergunta, o problema é trecho grande ou falta de full-text — daí a fusão RRF com
`websearch_to_tsquery('portuguese', ...)`. Não "conserte" baixando `--k`: conserte o chunking.
- **Não monte o vault em `/app`** dentro do container: `/app` é o código da API e o mount esconde
o pacote `app`, quebrando `from app.semantica import get_embedder`. Os scripts ficam em
`/opt/vault` e o vault em `/vault`; scripts de nível superior ainda precisam de
`sys.path.insert(0, '/app')` porque o diretório do script entra no path antes.
- **Trecho grande dilui o embedding.** O indexador corta em ~700 caracteres por parágrafo; se uma
busca falhar, verifique se o conteúdo está num trecho gigante.
- **O banco é só índice.** Apagar `lab.vault_*` e reindexar é sempre seguro; o markdown é a verdade.
- **O indexador roda na imagem da API, não no host.** O embedder (`sentence-transformers`)
não existe no Python do host nem no runtime do Hermes: rode
`docker run --rm --network armando_default -v <scripts>:/opt/vault:ro -v <vault>:/vault:ro
--env-file /home/armando/backend/.env -e POSTGRES_HOST=labmaker_db -w /app armando-api:deploy-v8.1
python /opt/vault/indexar.py /vault`. O `.env` do backend **não** traz `DATABASE_URL` (o compose
injeta) — por isso o `-e POSTGRES_HOST` e a montagem da rede `armando_default`.
- **Nunca escreva "agora faz X" ou "implementado" sem conferir o código no working tree e no `HEAD`.** Nota de decisão gravada antes do código existir vira contradição silenciosa (busca semântica devolve a nota como verdade). Se a mudança ainda não entrou no código, registre como **proposta/pendente** e atualize a nota só após o commit.
- **Não afirme o estado de versionamento do vault sem olhar o diretório.** `~/vault-labmaker` já é
repositório git com remoto (`github-vault`); oferecer "configurar o git do vault" ou dizer que as
notas "não estão versionadas" é contradição com o próprio ambiente. Antes de falar de git, leia o
estado real (`ls -a ~/vault-labmaker` mostra `.git/`, `git -C ~/vault-labmaker status -sb`), nunca
deduza de memória do que você viu antes.
- **Nunca escreva segredos** (`OPENROUTER_API_KEY`, senhas, tokens) no vault — ele é versionável e vai para
  git (trava de segurança da `arquitetura-padrao-vps`).
- **Versione só os artefatos do ciclo corrente.** O vault tem várias frentes abertas ao mesmo tempo
(`git status` mostra modificados e não rastreados de assuntos diferentes). Faça `git add` **por
caminho**, listando os arquivos da frente fechada, e nunca `git add -A`/`git add .` — senão você
comita trabalho alheio ainda em rascunho junto com o seu. Deixe os demais no working tree para a
frente deles fechar. Confirme ao Armando, no relatório, o que ficou de fora.
- **Cofre da VPS ≠ cofre pessoal do notebook:** o repositório `vault-labmaker` da VPS/GitHub não é necessariamente o mesmo cofre aberto no Obsidian do usuário. Antes de concluir que faltam notas ou sincronizar, confirme os caminhos de `.obsidian` no host remoto (ex.: via `ssh prof`). Ao levar o `vault-labmaker` para o notebook, prefira `git archive` ou `rsync` pela Tailscale — nunca copie a deploy key privada (`~/.ssh/vault_labmaker_deploy`) para a máquina pessoal.

## Conexão com o resto

Procedimento de operação e deploy: skill `labmaker-ops`. Como ler/escrever notas markdown no
Obsidian: skill `obsidian`. Aqui fica só o conhecimento do projeto e a busca dele.

## Estado

O tamanho do vault muda a cada decisão nova — não confie em número escrito à mão. Meça pelo
banco quando precisar citar:
`docker exec labmaker_db psql -U admin -d labmaker_db -At -c "select count(*) from lab.vault_nota; select count(*) from lab.vault_trecho;"`.
Cron `20 4 * * *` reindexa diariamente; o vault é um repositório git (`origin git@github-vault:prarmandosilva-rgb/vault-labmaker.git`, alias `github-vault` em `~/.ssh/config` com `~/.ssh/vault_labmaker_deploy`).
