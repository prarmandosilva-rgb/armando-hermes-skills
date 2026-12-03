# Fechamento de sessão do LabMaker

Receita para quem fecha o dia no projeto — Cline ou o próprio Hermes. O objetivo é
que `MEMORY`, `TODO`, `MAPA` e o diário descrevam **o estado real** depois do
deploy, com os mesmos números que estão na VPS.

## Ordem

1. Deploy já feito e revalidado em produção (IDs de imagem e `readiness` finais
   conhecidos). Documentar antes do deploy faz o diário descrever intenção.
2. Editar os 5 documentos, nesta ordem de dependência de conteúdo:
   - `MEMORY.md` — linha nova **no topo da tabela**, formato
     `| AAAA-MM-DD HH:MM (America/Sao_Paulo) | **decisão** | motivo | arquivos | commit |`.
   - `TODO.md` — fechar o que foi entregue, abrir o que ficou, manter aberta a
     nota de idempotência/1 worker se ainda valer.
   - `docs/MAPA.md` — bump da data no cabeçalho `> Atualização:` e, se nenhum item
     do mapa foi concluído, dizer isso explicitamente e repetir os percentuais.
   - `docs/HANDOFF.md` — imagens antes/depois, rollbacks, e qualquer gate novo.
   - `ops/diario_<AAAA-MM-DD>_sessao.md` — seção nova com causa medida, evidência
     e custo (tempo, chamadas, disco).
3. `bash scripts/healthcheck.sh --save` (snapshot final).
4. Commit das docs → pegar o hash → segundo commit preenchendo hash → push.
5. Conferir `git status --short` vazio e `git rev-list --left-right --count
   origin/deploy-v8.1...HEAD` = `0 0`.

## Hash-fill em dois tempos

A coluna Commit da linha nova nasce como ``| `PENDENTE` |``. Depois do commit das
docs, um segundo commit troca o marcador pelo hash curto:

```bash
cd /home/armando/backend
H=$(git rev-parse --short HEAD)
sed -i "s/| \`PENDENTE\` |/| \`$H\` |/" MEMORY.md
git add -A && git commit -m "docs: preenche hash do commit no MEMORY.md"
```

Motivo: preencher no mesmo commit alteraria o próprio hash. É a convenção do
projeto — o segundo commit é esperado, não ruído.

## O hook do mapa

O repo usa `core.hookspath=scripts/hooks` com um `pre-commit` que regenerate
`docs/mapa.html` e `publico_mapa/mapa.html` sempre que `docs/MAPA.md` muda, e os
adiciona ao commit:

```
[pre-commit] docs/MAPA.md alterado — regenerando docs/mapa.html...
```

Deixar rodar e não tentar commitar o HTML na mão. Use `git add -A` antes para o
hook não achar a árvore inconsistente.

## Editar linhas gigantes

`MEMORY.md`, `TODO.md` e o cabeçalho de `MAPA.md` são parágrafos de **uma linha
só**, com centenas de caracteres. Reescrever o parágrafo perde conteúdo e cria
diff ilegível. Procedimento:

- Localizar por trecho único e substituir com asserção:
  ```python
  assert old in texto, "trecho mudou — não editar às cegas"
  texto = texto.replace(old, novo, 1)
  ```
- Para inserir linha nova em `MEMORY.md`, achar o índice da linha mais recente
  (`texto.index("| 2026-")`) e inserir antes dela.
- No `TODO.md`, localizar a linha aberta pelo prefixo `- [ ] **[` e substituir a
  linha inteira, preservando `(arquivos: … | pronto quando: …)`.

## Pitfalls

- **Comando longo com heredoc + `&&` pode ser recusado pelo guard de ciclo de vida**
  ("scan budget exhausted"). Quebrar em passos curtos: um `git commit`, um
  `sed -i`, um `git push` por chamada.
- **Número estimado contamina o ciclo seguinte.** IDs de imagem, contagem de
  testes, `readiness` e disco vêm de medição; quem delega entrega os valores
  exatos e exige que sejam usados.
- **Percentual do MAPA não sobe por QA, correção ou cosmético.** Só sobe com item
  entregue e conferido; quando nada disso aconteceu, escrever "percentuais
  INALTERADOS" com os valores por extenso.
- **Registro de deploy precisa das duas imagens.** Se só o frontend mudou, dizer
  que `api` e `db` ficaram intocados e com quais digests.
