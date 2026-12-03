# Roster de alunos (equipes na SD + Ficha de Frequência)

Domínio para o professor parar de digitar nome de aluno: escolher a turma traz a
lista, o nº de equipes abre as tabelas, e a Ficha de Frequência sai preenchida.
Sem isso a aula prática no laboratório é inviável.

## Como está hoje (F1–F4 no ar)

Fluxo do professor em `/gerar`: seletor **"escolher turma do cadastro"** → campo de
nº de alunos se preenche sozinho → chips de nomes → ele toca na equipe de destino e
nos nomes → **Sugerir distribuição** (mesma regra do backend) → **Salvar na SD**.
Depois disso, `GET /api/sd/{id}/materiais` imprime a ficha com os nomes.

Rotas (todas `_exige_professor`):

| Rota | Contrato |
|---|---|
| `GET /api/turmas` | `[{id, nome, serie, qtd_alunos, n_ativos}]` — `n_ativos` é contagem de alunos ativos, é o número que substitui o digitado à mão |
| `GET /api/turmas/{id}/alunos` | `{turma:{id,nome,serie}, alunos:[{id,nome}]}` — **só ativos**, ordem alfabética, 404 em turma inexistente |
| `PUT /api/sd/{id}/equipes` | body `{turma?, equipes:[{nome?, alunos:[str]}]}` → grava `plano_json.equipes` + `plano_json.turma`; devolve `{equipes, total_alunos}` |

Schema (`app/schemas.py`): `EquipesIn`/`AlunosDaEquipe` normalizam espaços, cortam
nome > 80 chars, recusam nome repetido na mesma equipe, `extra="forbid"`, teto de
10 equipes e 60 alunos por equipe.

Persistência: `plano_json.equipes` é **snapshot** — se o roster mudar depois (aluno
novo, nome corrigido), a aula salva continua fiel ao que foi distribuído, e é isso
que torna a reimpressão confiável. Roster vivo (`alunos`/`turmas`) fica separado.

Render: `renderers._fichas_com_nomes` — com equipes no plano, sai **uma ficha por
equipe escolhida**, nome na coluna do aluno e colunas de aula em branco (a chamada é
do professor). Sem roster, a regra C11.1 (ficha por responsabilidade, linhas
calculadas por divisão) continua idêntica e há teste de compatibilidade garantindo.

## O que já existia no código (não reimplementar)

- `turmas(id, nome UNIQUE, serie, qtd_alunos)` — existia ociosa; era o ponto de partida.
- `app/distribuicao.py` — divide N alunos por K equipes de forma determinística
  (resto nas primeiras), só por **contagem, sem nomes**.
- `app/renderers.py` — bloco "Ficha de Frequência" imprimia linha em branco por vaga.
- `docs/specs/M2-portal-aluno.md` — especifica `alunos(nome, turma, ativo)` com login
  `matrícula@estudante...`. **O roster usa essa mesma tabela**, senão o M2 paga
  migração dupla.

## Convenção de nomes de turma (informada pelo Armando)

Série + sequência de dois dígitos: `101/102/103` (1ª série do EM), `201…` (2ª),
`301…` (3ª). Turma antiga fora do padrão (ex.: `3A`) é legado — não renomear sem
pedido, e não reaproveitar para teste.

Dados fictícios levam sufixo **`-DEMO`**: protege o professor do piloto (nunca vê
nome inventado na turma dele) e permite remoção com cascata em um comando:
`DELETE FROM turmas WHERE nome LIKE '%-DEMO';`.

## Decisões do Armando (fixas)

- Origem dos nomes: **CSV/planilha**, não foto/OCR (nome próprio + acento + homônimo
  transformam OCR em retrabalho do professor).
- **LGPD mínima:** nome + turma; sem CPF, sem matrícula, sem nota. Finalidade
  declarada (frequência), retenção até o fim do ano letivo.
- **Não** raspar a planilha online da SED (CPF + 5 dígitos é credencial de terceiro).
- Enquanto as turmas reais de 2027 não existem, o ambiente roda com 90 nomes
  **fictícios** (`scripts/seed_demo_alunos.sql`), com acento, nome composto e
  sobrenome longo de propósito — é o que quebra chip de 390 px. "Aluno 1" não testa nada.

## Fatias

| Fatia | Entrega | Estado |
|---|---|---|
| F1 | `migration_alunos.sql` + `scripts/importar_alunos.py` + 10 testes | concluída e **aplicada em produção** |
| seed | `scripts/seed_demo_alunos.sql` (101/201/301-DEMO, 90 nomes) | aplicado; idempotente |
| F2 | rotas de turmas/alunos + seletor e chips no Gerar SD | **concluída e deployada** |
| F3 | snapshot em `plano_json.equipes`/`turma` | **concluída e deployada** |
| F4 | Ficha de Frequência preenchida | **concluída e deployada** |
| F5 | e-mail institucional (matrícula) no roster + `GET /api/alunos/por-email` | código pronto em branch, **não** deployada |

## Turma real vinda da ficha de frequência da SED (PDF)

O extrato mensal de frequência da SED é a fonte mais fiel que existe para a virada
fictício→real: traz código e nome do curso, número da turma, disciplina, professor e a
lista de alunos com **matrícula**. Extractor pronto: `scripts/importar_turmas_pdf.py`
(dry-run por padrão; `--aplicar` grava; `--desativar-ficticias=-DEMO` desativa os alunos
fictícios e `--apagar-ficticias` apaga as turmas `-DEMO` para saírem do seletor).

Como os dados entram:

- `turmas.nome` = o número da turma (`203`, `204`, `205`, `302`); `turmas.serie` =
  `<curso> <turma>` (`Novo Ensino Médio Integral 203`), que é o texto que o documento
  imprime.
- `alunos.email` = `<matricula>@estudante.sed.sc.gov.br` — a mesma identidade da F5, sem
  ninguém digitar e-mail à mão.
- Turma fictícia: desativar `alunos.ativo = false` tira os nomes do roster, **mas não tira a
turma do seletor** — `turmas` não tem coluna `ativo`, então `-DEMO` fica listada com 0 alunos e
o professor relata que "o demo ainda aparece". Para desaparecer, apague a turma depois dos alunos
(`delete from alunos where turma_id in (select id from turmas where nome like '%-DEMO%');
delete from turmas where nome like '%-DEMO%';`). É seguro: nenhuma FK de `planos_aula` aponta
para `turmas` — o plano guarda o **nome** da turma como texto — e `fechamentos_sd` estava vazio;
confirme com `select conrelid::regclass, conname from pg_constraint where confrelid='turmas'::regclass;`
antes de apagar. Turma legada sem aluno (ex.: `3A`) segue a mesma regra: apagar em vez de
renomear, se o usuário pedir lista limpa.

Leitura do PDF (o que quebra na primeira tentativa):

- O `pypdf` **junta o cabeçalho com a linha do aluno** no texto extraído
  (`…FICHA DE FREQUÊNCIA\n4554863602ELOYSA DIAS MOREIRA 0`). Regex de aluno ancorada em
  `^…$` devolve **zero aluno** e o script "passa" com 0 importado. Use busca sem âncoras
  (`(?<!\d)(\d{10})\s*(Nome…)`) e confira a contagem antes do `--aplicar`.
- A ficha escreve lixo de coluna no fim do nome (`. . . 0`) e **trunca em ~40
  caracteres** (`FABIO HENRIQUE DE OLIVEIRA ALMEIDA V`, `CARLA ADRIANA RODRIGUES CORREA
  DA`). O truncamento é da fonte: não completar inventando o restante do nome.
- Dedupe por **matrícula**, não por nome: homônimo existe, matrícula não se repete.
- Guarde os PDFs usados (uma cópia fora do repo) — reimportar o mesmo arquivo tem de ser
  reproduzível depois que a lista impressa se perder.

Caveat do upsert por `(turma_id, nome)`: se a professora **corrigir um nome** no portal,
o registro corrigido é um nome novo — reimportar o mesmo PDF cria a linha antiga de novo e
as duas ficam ativas. Depois de correção manual, reimportar só com a lista efetivamente
nova, ou desativar a linha com o nome truncado antes.

## Contrato do importador

`python scripts/importar_alunos.py --arquivo alunos.csv [--dry-run] [--turma X] [--substituir] [--destino-producao]`

- CSV `turma;nome` ou `turma,nome`, cabeçalho opcional, BOM/CRLF, `#` comentário.
- Turma inexistente = linha inválida; **o importador nunca cria turma**.
- Upsert por `(turma_id, nome)`: `inserido` / `reativado` / `ja_existia`, exit 1 se
  houver inválida (mesmo gravando o resto).
- **`--substituir`** = virada de lista (fictício → real): desativa (`ativo=false`,
  **não apaga**) quem não veio no CSV, contando `desativados`; reimportar a lista
  completa reativa. Comando do ano que vem:
  `--arquivo 101.csv --turma 101 --substituir --destino-producao`.
- Travas: exige `DATABASE_URL` explícito e **aborta se o banco for `labmaker_db`
  sem `--destino-producao`**. Nunca lê o `.env` de `/home/armando/backend`.

Antes de aplicar a migration em produção: `select nome, count(*) from turmas group
by 1 having count(*) > 1;` — a unicidade de `turmas.nome` falha se houver duplicata,
no meio do DDL.

`ON CONFLICT (nome)` funciona porque a unicidade é **índice** (`uq_turmas_nome`),
então não aparece em `pg_constraint` — conferir com `pg_indexes`.

## F5 — matrícula como identidade (ponte para a M2)

O e-mail institucional é a identidade do aluno (`matricula@estudante.sed.sc.gov.br`),
mas a coluna `email` é **nullable**: o cadastro do aluno ainda não existe, e
`NOT NULL` travaria o roster que já está em produção.

- `migration_alunos_matricula.sql`: `ALTER TABLE alunos ADD COLUMN IF NOT EXISTS
  email TEXT` + índice único **parcial e case-insensitive**
  (`CREATE UNIQUE INDEX uq_alunos_email ON alunos (lower(email)) WHERE email IS
  NOT NULL`). Parcial porque nome de aluno sem matrícula ainda é válido.
- Importador aceita 3ª coluna opcional (`matricula`/`matrícula`/`email`/`e-mail`):
  11 dígitos → e-mail completo; e-mail só do domínio `@estudante...` e em
  minúsculas; qualquer outro formato = linha inválida (não cria nada).
- Conflito de e-mail em **outro** aluno = linha inválida, sem sobrescrever.
- `GET /api/alunos/por-email?email=` (`_exige_professor`): resolve
  matrícula → `{id, nome, turma_id, turma, ativo}`; 422 para domínio inválido,
  404 para não cadastrado. **Não** autentica aluno nem cria sessão — isso é M2.

Pitfall do importador: nome repetido na planilha com matrícula diferente
**atualiza** o e-mail do registro existente (upsert por `turma_id + nome`). Se a
planilha vier com matrícula trocada, ela sobrescreve — conferir a lista antes de
rodar contra produção.

**Divergência com a spec da M2 (resolvida, não ignorada).** O DDL de rascunho em
`docs/specs/M2-portal-aluno.md` declara `alunos(turma TEXT, email NOT NULL UNIQUE)`;
o schema real já em produção é `turma_id INT` FK para `turmas`, sem e-mail. Aplicar
o rascunho como está quebraria a tabela com os 90 alunos fictícios. A F5
acrescentou o e-mail sobre o schema real e deixou na spec um bloco de
reconciliação dizendo que o rascunho **não** deve ser aplicado como está. Regra:
quando uma spec antiga divergir do banco vivo, reconciliar no banco real e
corrigir a spec — nunca "aplicar a spec" por cima do que já existe.

## Pitfalls de UI que a auditoria mobile pegou

- **Seletor novo ao lado de campo livre existente = duplicidade.** Ao introduzir o
  select de turma, o input de texto continuou visível e os dois passaram a mostrar
  valores diferentes/iguais na mesma tela. Renderize o campo livre **só quando o
  cadastro estiver vazio** (`turmasComAlunos.length === 0`); com cadastro, o select
  é a única fonte.
- **Lista longa de chips empurra o CTA para fora da tela.** 28 nomes em botões
  `text-sm` ocupam uma linha cada e o botão "Gerar SD" vira rolagem infinita: use
  `text-xs`, `px-2 py-0.5` e um container `max-h-56 overflow-y-auto` própria.
- **Turma sem alunos polui o seletor.** Filtre `n_ativos > 0` **nas próprias `<option>`**, não
  só na decisão de mostrar o campo livre: a rota devolve todas, inclusive a legada vazia, e a
turma cujo único conteúdo foi desativado continua escolhível (0 alunos → roster vazio → trilha
sem nome). Filtrar na UI esconde o sintoma; apagar a turma resolve a causa.
- Julgar largura de chip por screenshot engana; se a dúvida for layout, medir
  `getBoundingClientRect().width` e `getComputedStyle(btn).display` no browser.
