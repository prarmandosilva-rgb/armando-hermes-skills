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

Antes de perguntar ao Armando "como a gente decidiu X?" ou de propor mudar algo pedagógico:

```bash
/home/armando/labmaker/vault/buscar.sh "por que a ficha de frequência saiu" --k 3
```

A busca é híbrida (semântica + full-text em português, fundidas por RRF): funciona com sinônimo e
com palavra exata. Filtre por tipo quando souber: `--tipo decisao|fonte|componente|operacao|moc`.

## Escrever uma nota

**Gatilho obrigatório:** sempre que uma decisão de arquitetura, pedagogia ou modelo for fechada com o Armando no chat, gravar/atualizar a nota no vault e rodar `indexar.sh` **na mesma entrega**, antes de passar para o próximo assunto ou fazer `handoff`.

Só depois de uma decisão nova ou de uma fonte nova — não a cada conversa.

1. Escolha a pasta pelo tipo: `10-fontes`, `20-decisoes`, `30-componentes`, `40-operacao`, `50-pesquisas` (saída de pesquisa não verificada, sempre `confiavel: false`), `00-inbox`.
2. Título em **frase** (`Ficha de frequência sai do documento de apoio`), não em categoria.
3. Frontmatter obrigatório: `tipo`, `data`, `fonte`, `tags`. Sem `fonte`, a nota não vale.
4. Registre o **porquê**, não só o quê. Decisão sem motivo vira capricho na próxima sessão.
5. Linke com `[[Outra nota]]` e acrescente a nota no MOC `LabMaker.md` quando for estrutural.
6. Reindexe: `/home/armando/labmaker/vault/indexar.sh` (só o que mudou é re-vetorizado).

**Decisão que muda se EDITA na nota existente, não gera nota nova.** Quando o Armando revisa algo
já decidido (ex.: documento que sai de um lugar e vira documento próprio), reescreva o corpo da
nota, mantenha o slug e acrescente a data da revisão dentro do texto. Duas notas vivas sobre a
mesma decisão com conteúdos diferentes é o pior resultado possível: a busca devolve as duas e a
mais antiga tem a mesma autoridade da nova.

## Pitfalls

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
- **Nunca escreva segredos** (`OPENROUTER_API_KEY`, senhas, tokens) no vault — ele é versionável e vai para
  git (trava de segurança da `arquitetura-padrao-vps`).
- **Cofre da VPS ≠ cofre pessoal do notebook:** o repositório `vault-labmaker` da VPS/GitHub não é necessariamente o mesmo cofre aberto no Obsidian do usuário. Antes de concluir que faltam notas ou sincronizar, confirme os caminhos de `.obsidian` no host remoto (ex.: via `ssh prof`). Ao levar o `vault-labmaker` para o notebook, prefira `git archive` ou `rsync` pela Tailscale — nunca copie a deploy key privada (`~/.ssh/vault_labmaker_deploy`) para a máquina pessoal.

## Conexão com o resto

Procedimento de operação e deploy: skill `labmaker-ops`. Como ler/escrever notas markdown no
Obsidian: skill `obsidian`. Aqui fica só o conhecimento do projeto e a busca dele.

## Estado

O tamanho do vault muda a cada decisão nova — não confie em número escrito à mão. Meça pelo
banco quando precisar citar:
`docker exec labmaker_db psql -U admin -d labmaker_db -At -c "select count(*) from lab.vault_nota; select count(*) from lab.vault_trecho;"`.
Cron `20 4 * * *` reindexa diariamente; o vault é um repositório git (`origin git@github-vault:prarmandosilva-rgb/vault-labmaker.git`, alias `github-vault` em `~/.ssh/config` com `~/.ssh/vault_labmaker_deploy`).
