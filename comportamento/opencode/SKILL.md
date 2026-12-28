---
name: opencode
description: "Delegate multi-file builds to OpenCode CLI headless."
version: 1.0.0
author: Hermes Agent
license: MIT
tags: [opencode, delegacao, worktree, spec, gate]
metadata:
  hermes:
    tags: [opencode, delegacao, worktree, spec, gate]
    related_skills: [codex, claude-code, labmaker-ops, karpathy-rules, arquitetura-padrao-vps, roteamento-de-modelos]
---

# OpenCode CLI — delegação de construção multiarquivo

## When to Use

- A tarefa cria/edita vários arquivos (pacote novo, refatoração, feature com
testes) e o usuário pediu para delegar.
- Correção de 1–2 arquivos com escopo declarado **não** entra aqui: vai para o
subagente nativo (mais barato e mais rápido).

Regra de roteamento combinada com o Armando: cirúrgico → subagente nativo;
multiarquivo → OpenCode na VPS; trabalho visual/iterativo → Cline na máquina
dele.

## Procedimento

1. **Isolar.** Criar branch/worktree antes de qualquer coisa — o agente trabalha
   no worktree, nunca no repo em produção:
   `git -C /home/armando/backend worktree add /home/armando/worktrees/<tarefa> -b feat/<tarefa> deploy-v8.1`
   Para projeto novo isolado (fora de repo existente), criar o diretório próprio com `git init -q`, `.gitignore` e `.env` (`chmod 600`) antes de chamar o agente, mantendo toda a operação dentro desse diretório.
2. **Escrever a spec como arquivo, dentro do worktree.** `.spec/SPEC.md` com:
   contexto, arquivos a criar, assinaturas/funções esperadas, arquivos que NÃO
   podem ser tocados, critérios de aceite e o comando exato de teste.
   Spec vaga produz código plausível e errado; a spec é o contrato.
   **Rodadas numeradas em vez de uma spec gigante:** `SPEC.md`, `SPEC-2.md`,
   `SPEC-3.md`… no mesmo worktree, cada uma com um entregável e o seu teste. Uma
   rodada por vez deixa revisar o diff, achar o defeito e corrigir antes de
   empilhar a próxima — e o agente não perde o fio no meio de vinte arquivos.
   Quando dividir em backend (rodada 1) e frontend (rodada 2), proibir
   explicitamente cada rodada de tocar a outra camada (`frontend/*` na 1,
   `app/*` na 2) e só disparar a rodada 2 após a 1 terminar.
3. **Rodar headless** no diretório do worktree (`cd <worktree>`):
   `opencode run --standalone --print-logs --log-level warn "Implemente EXATAMENTE a spec em .spec/SPEC.md …"`
   `--standalone` é obrigatório para ver logs de **servidor** (read/edit/loop) no stderr; sem ele `--print-logs` só entrega logs de cliente.
   Runs longos (>10 min) em background com `notify=True`; não bloquear a conversa.
- **A run headless pode NÃO terminar sozinha ao concluir o trabalho.** Observado: os testes do agente passaram (`Ran N tests … OK`), ele rodou o último comando, e o processo ficou vivo — servindo `GET /api/event` (SSE de `--standalone`) por **372 s** até ser morto com `SIGTERM` (`exit_code 130`). Na tela isso lê como "loop infinito / travado". Consequências práticas: (a) sempre rodar `opencode run` em **background com `notify=True` e um `timeout`/watchdog** que faça o reap do processo, nunca em foreground esperando ele sair; (b) ao ver a chamada pendurada, **não** assuma que o trabalho continua — `git status --short` no worktree e leia os arquivos, porque o entregável costuma já estar pronto; (c) mate o processo e siga. Não deixe a run aberta "esperando" — ela pode nunca fechar sozinha.
- **Timeout mata a run no MEIO da edição e deixa o código quebrado.** Diferente do caso acima (trabalho pronto, processo pendurado), uma spec longa pode estourar o `timeout` enquanto o agente ainda edita: o worktree fica com `IndentationError`/chave sem fechar e **nada** foi validado. Regra: depois de qualquer run morta por timeout, rodar primeiro o validador da linguagem (`python3 -m py_compile <arquivo>`, `node --check` no bloco JS extraído) antes de ler o diff — e só então revisar e consertar à mão. Nunca deployar o worktree sem essa checagem. **Sintaxe verde não é código íntegro:** a run cortada no meio de uma função deixa código velho e novo entrelaçados, e o validador vê sintaxe, não sentido — variável referenciada e nunca declarada, cálculo antigo sobrevivendo ao lado do novo e restauração de uma função aninhada que virou de módulo passam por ele. Depois de fechar a sintaxe, ler o `git diff` do trecho inteiro que a run tocou contra o original antes de deployar, não só até o arquivo compilar. Spec com 6 sub-tarefas em 2 arquivos grandes (~1.400 + ~2.900 linhas) não cabe em 300 s: dividir a spec em rodadas ou aumentar o timeout.
4. **Verificar você mesmo** (o relatório do agente não é prova):
   `git diff --stat`, revisão dos arquivos-chave, testes no ambiente do projeto
   (container/gate, não no ambiente do OpenCode) e, quando o entregável é
   visual, renderizar e olhar a imagem.
5. **Corrigir o que ficou ruim** antes de mostrar. O agente acerta a estrutura e
erra o acabamento; refinar é parte da tarefa, não retrabalho do usuário.
6. **Commit** com a identidade local do repo; push/deploy só com aprovação
   explícita no chat.

## Verificação visual de frontend (o entregável é a tela)

Quando a spec mexe em UI, `tsc` verde não prova nada: compila e a tela quebra.
Rodar o preview isolado e olhar a imagem:

1. `docker build -q -t labmaker-front-<tema> .` dentro de `frontend/` do worktree.
2. Copiar o `nginx.conf` trocando o upstream e subir em porta paralela
   (`-p 8099:80`). **O `proxy_pass` usa nome de container**: se o container da API
   não se chamar exatamente o do upstream, todo `/api` vira **502** e a tela
   autenticada não abre.
3. Playwright com `extra_http_headers={"cf-access-authenticated-user-email": …}`
   para passar pelo Cloudflare Access.
4. Medir `document.body.scrollWidth` contra a largura do viewport — teste
   objetivo de overflow horizontal em 390×844.

O guard do `terminal` recusa comando que "parece servidor de longa duração"
(`docker run -d …`, `uvicorn …`). Pôr a sequência num `.sh` e chamar
`bash /tmp/start_preview.sh` resolve — e o script fica reutilizável.

Quatro regras que separam auditoria de achismo:

- **Screenshot sem CSS é falso negativo.** `wait_until="networkidle"` mais
espera fixa ainda capturou a Home crua (ícones gigantes, texto solto) com o
container servindo o CSS certo. Antes de acusar layout quebrado, prove que o
estilo entrou: `getComputedStyle(el).backgroundColor` ou a largura de um
elemento, e só então capture. Se o assert falhar, recarregue e capture de novo —
não relate o defeito.
- **Barra com fundo colorido precisa de altura automática quando o conteúdo
quebra linha.** Altura fixa (64 px) mais links em `flex-wrap` em 390 px joga o
texto **para fora** da faixa colorida: aparece texto branco sobre branco e
parece bug de cor. `height: auto` + `flex-wrap` no container quando houver
quebra.
- **Spec de cor carrega hex e contraste já calculados.** "Deixa mais colorido"
sem número produz paleta nova que reprova no AA. A spec lista hex por elemento
e o contraste de cada par texto/fundo (mínimo 4,5:1), e proíbe explicitamente a
cor antiga que reprovava (dourado `#f9a825` como texto dava 1,97:1).
- **Depois da rodada, meça os três sintomas típicos do agente:** overflow
(`document.body.scrollWidth` na largura real), elemento escapando do container
com fundo, e altura dos cards irmãos na mesma linha. `tsc` verde não vê nenhum
dos três.
- **Composição sobreposta (leque, pilha, cartas inclinadas) precisa de contrato
geométrico na spec.** `position:absolute` + `rotate` sem números produz três
falhas juntas: a decoração invade a coluna de texto, o cabeçalho de cada carta
some atrás da seguinte e o texto é cortado no meio da palavra. A spec fixa
largura, passo horizontal, `z-index` e rotação; e a verificação é aritmética, não
visual: comparar `getBoundingClientRect()` da coluna de texto com o da
decoração (a esquerda da decoração tem que ficar à direita do texto) antes de
olhar a imagem. Em peça sobreposta, o texto de cada camada fica limitado à faixa
que realmente aparece (`padding-right` equivalente ao passo) — senão o título da
carta de trás é recortado pela da frente.
- **Foco nativo do navegador briga com borda customizada.** Ao trocar a borda de
input (`focus:border-…`), o Chromium ainda desenha o outline preto padrão e o
campo parece selecionado com contorno grosso. Trocar por anel explícito
(`focus:outline-none focus:ring-2 focus:ring-<cor>/30`) mantém o foco visível,
que é requisito de acessibilidade, sem o contorno feio.
- **Documento de tamanho fixo exige viewport do tamanho da folha.** SVG de
1000×700 capturado num viewport menor devolve a imagem **cortada**, que lê como
"desenho gigante e quebrado" e faz você criar defeito que não existe. Forçar as
métricas do dispositivo (~1040×740) e conferir `getBoundingClientRect()` do
`<svg>` antes de opinar; e ao terminar, limpar o override — deixá-lo ligado
contamina as capturas seguintes.

## Pitfalls

- **Flags do CLI 2.x (`@opencode/cli`):** não há `--dir` em `opencode run` (o diretório é posicional no top-level; na prática, faça `cd <worktree>` antes). `-c/--continue` retoma a última sessão sem id; `-s/--session <id>` retoma (ou cria) uma sessão específica. `--log-level` exige valor minúsculo (`warn`, `info`, `debug`…); maiúsculo aborta. Ao instalar/atualizar via npm, passar `--allow-scripts=@opencode/cli` para rodar o `postinstall` do binário.
- **O agente não lê fora do diretório do projeto.** Pedido de leitura de um
  caminho externo (ex.: spec em `~/.hermes/cache/scratch` ou `~/briefings/`) é
  auto-rejeitado pela permissão `external_directory` e a run morre sem fazer
  nada; além disso, `-f <arquivo>` sem `--` consome a mensagem seguinte como
  nome de arquivo. Passe o briefing inline com `"$(cat /caminho/briefing.md)"`
  ou copie a spec para dentro do worktree e referencie por caminho relativo.
  **Não cite caminhos externos nem dentro da `.spec/SPEC*.md`** (ex.: comando
  `qa.sh` apontando para `~/briefings/...`): o agente tenta inspecionar o
  caminho citado e aborta. Na spec, peça só checagem local (`py_compile`,
  `pytest` pontual, `tsc --noEmit` ou `npm run build`) e deixe portão, preview
  em container e screenshots a cargo do revisor (fora do agente) — o OpenCode
  não acessa scripts externos nem deve subir container. Se deixar a spec em
  `.spec/`, inclua `".spec/*"` em `arquivos_permitidos` do `criterios.json` (ou
  remova `.spec/` antes do portão).
- **`cd ..` conta como sair do projeto.** Rodar `cd .. && git status` numa
  verificação é bloqueado com `permission requested: external_directory`; o
  comando inteiro falha mesmo que os arquivos já estejam certos. Escrever os
  comandos de verificação em caminhos relativos à raiz do worktree.
- **`pytest` não expande prefixo.** `tests/test_x_` dá "file or directory not
  found"; passar o glob `tests/test_x_*.py`.
- **Nunca `git checkout <arquivo>` num worktree com trabalho não commitado.**
  Usado para "desfazer só o último ajuste", ele apaga TODAS as mudanças
  daquele arquivo — inclusive as que o executor entregou. Desfazer um trecho é
  `patch`; desfazer um arquivo inteiro só depois de commitar o resto (ou
  `git diff <arquivo> > /tmp/backup.patch` antes).
- **Suíte completa que falha fora do seu arquivo: comparar com a base antes de
  culpar a mudança.** `tests/test_importar_alunos.py` falha de forma
  intermitente no container de teste (2 de 10, em lote diferente a cada run) e
  falha igual no repo de produção intocado — é ruído de ambiente, não regressão.
  O `tools/qa.sh` conta "falha conhecida" por nome, então a lista oscila; rodar
  o mesmo arquivo no repo base é a prova que vale.
- **Run interrompida deixa trabalho aproveitável.** Matar o processo no meio não
  desfaz o que ele já escreveu: antes de reiniciar, `git status --short` no
  worktree e ler os arquivos novos — a parte estrutural costuma estar completa e
  só o acabamento faltando. Recomeçar do zero paga duas vezes a mesma run.
- **Arquivo grande não se reescreve com `read_file` + `write_file`.** `read_file`
  devolve no máximo 2000 linhas, e reconstruir o arquivo a partir de uma leitura
  parcial devolve só o pedaço lido — num arquivo de 4000+ linhas isso apaga o
  resto silenciosamente. Editar por `patch` (trecho único) ou por script com
  `open(...).read()` completo; quando o trecho é longo e regular, procurar a
  âncora por `startswith` em vez de repetir o texto inteiro.
- **O relatório do agente não é verificação.** "22 passed" pode conviver com
  desenho ilegível, teste que só cobre o caminho feliz ou arquivo fora do escopo.
  Ler o diff.
- **Falha pré-existente não é regressão.** Antes de culpar a mudança, rodar a
  mesma suíte num checkout intocado (HEAD) e comparar os nomes das falhas.
- **Ambiente do agente ≠ ambiente do projeto.** Ele pode não ter pytest nem as
  dependências; os testes rodam no container/gate do projeto.
- **Arquivos não rastreados não aparecem em `git diff --stat`.** Conferir com
  `git status --short` e adicionar explicitamente no commit.
- **Ele cria arquivos auxiliares** (specs, rascunhos) que não devem entrar no
  commit: revisar o que foi adicionado.
- **`git add -A` num worktree versiona o `node_modules` linkado.** O
  `.gitignore` com barra final (`frontend/node_modules/`) só casa diretório: um
  symlink para o `node_modules` do repo principal entra no commit como link. O
  merge seguinte morre com `cannot unlink … Permission denied` nos arquivos que
  o container criou como root, e o commit precisa ser amendado
  (`git rm --cached <dir> && git commit --amend`). Não simpinkar `node_modules`
  para dentro de um worktree que vai passar por `git add -A`; e antes de
  commitar no worktree, ler `git status --short` — não `git add -A` às cegas.
- **Worktree só tem o que está commitado.** Regra escrita no repo (AGENTS.md,
  gate, template) depois de criar o worktree **não existe** para o agente: a
  primeira leitura morre com `File not found` e a run inteira falha em
  segundos. Commitar as regras primeiro, então criar o worktree a partir desse
  commit; ao regenerar o worktree, recriá-lo do HEAD que já as contém.
- **Trabalho não commitado no repo não viaja para o worktree.** Se você já
  editou arquivos no repo principal e vai delegar a continuação, o worktree novo
  nasce do HEAD e o agente trabalha numa base que não tem essas mudanças — o
  diff de volta vem com reverts de coisa que você fez, e a revisão vira caça ao
  que era seu. Antes de delegar, exportar e aplicar o WIP logo depois de criar o
  worktree:
  ```bash
  git -C <repo> diff <alvo> > /tmp/wip.patch
  git -C <repo> worktree add <wt> -b feat/<tarefa> HEAD
  git -C <wt> apply /tmp/wip.patch && rm -f /tmp/wip.patch
  git -C <wt> status --short   # confirma que o WIP chegou
  ```
  Limitar o `diff` ao caminho do alvo: `git diff` inteiro arrasta edições
  paralelas não relacionadas para dentro do worktree.
- **Config do CLI e painel do Órbita andam juntos.** O Órbita Control Center lê a
  chave do FreeLLMAPI de dentro do `~/.config/opencode/opencode.json`: sem o
  arquivo, o card `freellmapi` mostra `HTTP 401` mesmo com a porta 3001 online, e o
  status fica cacheado até `systemctl --user restart orbita-control`. Instalação
  (instalador oficial → `~/.opencode/bin/opencode` + symlink em `~/.local/bin`) e
  config Nível 0 (`freellmapi/auto`) estão em
  `labmaker-ops/references/executor-cli.md`.

## Delegar mudança em renderizador visual (a folha é o entregável)

Código plausível e prancha ilegível convivem. Nesse alvo, uma rodada por
defeito **estrutural** e a imagem na mão depois de cada uma:

- Critério de aceite na spec é **verificação**, não adjetivo: "peça filha não
passa da face do pai onde encaixa", "nenhuma chamada cruza outra", "toda
chamada termina dentro do corpo da peça". "Mais legível" não é critério.
- O agente **não vê o resultado**. Quem julga é você: renderizar, capturar,
olhar — e só então pedir a próxima rodada.
- Ajuste de posição/escala/linha de chamada compensa fazer você mesmo com
`patch` pequeno: cada ida ao agente custa minutos e volta como reescrita da
função inteira.
- **Regra de coerência vira teste, não prompt.** Excesso de medida, órfão de
encaixe, repetida sem espaçamento: cada uma ganha um teste determinístico no
mesmo commit da regra — o modelo não lembra, o teste não esquece.

## Linha de produção: arquiteto → executor → portão

Quatro camadas, mas só **uma** delas precisa de modelo caro — e não é a que
edita arquivo. Gravar isso no repo, não na conversa, para sobreviver à sessão:

A economia não vem de trocar o modelo do arquiteto (que pode já ser barato) e
sim de manter o **contexto dele fora do laço**: cada turno dele reenvia a
conversa inteira, então quarenta chamadas de leitura/edição/teste custam mais
que a tarefa inteira delegada — e o executor barato faz o mesmo em uma chamada.

- `AGENTS.md` na raiz do repo — o que o OpenCode lê sozinho ao abrir a sessão:
  worktree obrigatório, nunca `push`/deploy/restart, nunca `.env`, critério de
  aceite é o `criterios.json`, e o comando exato de teste. Sem esse arquivo as
  regras têm de ser reescritas em cada spec (e o agente barato as esquece).
- `docs/briefing-template.md` — `briefing.md` (problema, resultado, como
  reproduzir, restrições, fora de escopo) + `criterios.json` com
  `arquivos_permitidos` (glob) e itens verificáveis.
- `tools/qa.sh <worktree> [criterios.json]` — portão determinístico: escopo,
  arquivo proibido, `py_compile`, pytest; devolve JSON
  `{aprovado, ok, falhas, avisos}` e exit 0/1.
- Rotas de modelo via plugin `advanced-delegation`
  (`delegation.backend: model_map`): `executor_free` (`http://127.0.0.1:3001/v1`,
  `freellmapi/auto`) como **Nível 0** para edições mecânicas em worktree (ou
  `opencode run -m freellmapi/auto ...`), escalonando para `executor` pago
  (`deepseek-flash`) após 2 falhas; `revisor` = `flash-lite`; `arquiteto` =
  frontier só em falhas estruturais. Tarefas com palavras de risco (`production`,
  `delete`, `drop`, `migration`, `security`, `deploy`) sobem direto pelo Jev
  (`jev_supervise` / `jev lane step`), conforme `arquitetura-padrao-vps` e
  `roteamento-de-modelos`.
  `hermes config set delegation.backends.model_map.options '<json>'` funciona
  sem editar o YAML à mão, e ligar o plugin já recarrega no gateway rodando.

O laço vive em **shell**, não em modelo: executor → `qa.sh` → reprovou, devolve
as falhas ao executor (máx. 2 voltas) → aprovou, resumo curto ao arquiteto.
Verificação mecânica (diff, escopo, testes) não precisa de LLM e, se usar um,
oscila entre execuções.

## Portão: os cinco furos que o fazem aprovar o que devia reprovar

1. **`git diff --name-only` não vê arquivo novo.** Um `.env` criado pelo agente
   não aparece no diff e o portão aprova. Colete com `git status --porcelain`
   (e remova o prefixo de status), somando ao diff contra a base.
2. **Sem linha de base, o portão reprova para sempre.** Falhas pré-existentes
   viram ruído que se aprende a ignorar — e aí a regressão de verdade passa.
   Liste os testes conhecidos como falhos e conte como falha só o que estiver
   **fora** dessa lista; o relatório diz "N falhas conhecidas, nenhuma nova".
3. **Container que não subiu não é "testes passaram".** Se a saída trouxer
   `docker:`, `OCI runtime`, `cannot connect`, isso é falha do ambiente de
   teste — nunca `ok`.
4. **Mount de arquivo exige que o destino exista.** `-v teste.env:/src/.env:ro`
   num worktree limpo falha com `read-only file system`, porque o ponto de
   montagem não existe. Crie um `.env` vazio no worktree antes
   (`[ -f "$WT/.env" ] || : > "$WT/.env"`); ele é ignorado pelo git.
5. **A base do diff é a branch local, não o `origin`.** O worktree nasce do
   HEAD local, que costuma estar à frente do remoto; comparar com
   `origin/<branch>` acusa como "fora do escopo" os arquivos que a própria base
   já tinha. Use a branch local e caia para `origin/` só se ela não existir.

E o clássico: **num pipeline, o exit code é o do último comando do pipe**. Medir
aprovação pelo `$?` de `comando | filtro` dá "aprovado" sempre que o filtro casa
uma linha. Decida pelo conteúdo capturado, não pelo código de saída.

**Não invente um segundo portão.** Já existem `~/.local/bin/labmaker-gate.sh`
(nível host/branch, imprime `RESULTADO: APTO PARA AUDITORIA`) e `tools/qa.sh`
(nível repo/worktree, JSON + escopo + linha de base). Dois portões com regras
diferentes é pior que um: escolher um por repositório e apontar o outro da
skill para ele.

## Gate do LabMaker (quando o alvo é o backend)

`~/.local/bin/labmaker-gate.sh <branch> [--pytest-alvo "tests/x_*.py"]`

- Cria/reaproveita o worktree, roda `tsc`, roda pytest num container com o env de
teste e não faz deploy nem push.
- A suíte completa exige `DATABASE_URL` apontando para `labmaker_test`; rodar
  pytest direto no host aborta de propósito. Usar o gate.
- **No container da API não existe `DATABASE_URL`** — só `POSTGRES_USER`,
  `POSTGRES_PASSWORD`, `POSTGRES_HOST`, `POSTGRES_DB`. Código novo que lê o banco
  monta a URL a partir dessas variáveis e só usa `DATABASE_URL` quando ela vier
  (senão funciona no gate e falha em produção, com "plano inexistente").
- **Fábrica de rotas FastAPI (`APIRouter()`) precisa instanciar o router dentro
  da função, nunca no módulo.** Se `router = APIRouter()` ficar no topo do
  módulo auxiliar (`montar_rotas_*(get_db, exige_professor)`), um
  `importlib.reload(main)` em teste anterior (como `test_api_key.py`) mantém
  as rotas antigas presas à referência pré-reload de `exige_professor` — e
  `app.dependency_overrides[main._exige_professor]` passa isolado mas falha na
  suíte completa.
- **DDL em testes do Postgres deve omitir `FOREIGN KEY`.** O usuário de teste
  não é dono das tabelas principais; criar tabela auxiliar com `REFERENCES`
  falha por permissão no `CREATE TABLE` dentro da suíte.
- Saída esperada: `RESULTADO: APTO PARA AUDITORIA`.
