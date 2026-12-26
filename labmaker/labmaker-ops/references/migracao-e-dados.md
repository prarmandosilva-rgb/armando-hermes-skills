# Migrações, DDL e entregas que tocam dados

Checklist para auditar (e executar) mudança de schema, importador ou qualquer
script que escreve no Postgres do LabMaker.

## Convenção do repo

- DDL idempotente em `migration_<assunto>.sql` na **raiz** do repo, aplicado à mão:
  `psql "$DATABASE_URL" -v ON_ERROR_STOP=1 -f migration_x.sql`. Nada aplica
  migração no startup do container; deploy não é migração.
- Réplicas em SQL puro usam `CREATE TABLE IF NOT EXISTS` / `ADD COLUMN IF NOT
  EXISTS` — reaplicar duas vezes tem de sair com exit 0 e sem NOTICE de erro.
- Testes: `tests/conftest.py` **trava** `DATABASE_URL` no banco `labmaker_test` e
  aborta a sessão se apontar para produção. Não tentar driblar a trava.
- O banco de teste tem fixture própria (uma `turmas` fictícia), **não** os dados
  de produção. Antes de montar CSV de teste, ler o fixture:
  `psql -U admin -d labmaker_test -c "select * from turmas;"` — importar com o
  nome de turma de produção resulta em "turma não existe" e esconde o bug real.

## Rodar script/CLI contra o banco de teste a partir do host

O host não resolve o serviço `db`; use a rede do compose e o env de teste:

```bash
printf 'turma;nome\n<nome da turma do fixture>;Ana Souza\n' > /tmp/alunos.csv
docker run --rm --network armando_default \
  -v <worktree>:/src:ro -v /tmp:/dados:ro \
  --env-file /home/armando/.labmaker-test.env armando-api:deploy-v8.1 \
  sh -c "cd /src && python scripts/<script>.py --arquivo /dados/alunos.csv"
```

## Provisionar banco de teste isolado (`labmaker_test`)

Em host novo ou migrado (quando `/home/armando/.labmaker-test.env`, `/home/armando/.labmaker-src.env` ou `labmaker_test` ainda não existem):

1. **Role e banco isolados** (sem tocar em dados de produção):
   - Gerar senha com `openssl rand -hex 32` e **nunca** imprimi-la (nem parcialmente).
   - Criar role `labmaker_test_user` com `LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE`.
   - Criar banco `labmaker_test` pertencente a `labmaker_test_user`.
   - Revogar `CONNECT` em `labmaker_db` de `PUBLIC` (mantendo o dono `admin`).
2. **Schema e seed**:
   - Clonar apenas o schema de produção (`pg_dump --schema-only`) para `labmaker_test` — nunca copiar dados reais.
   - Aplicar `tests/seed_test.sql` no `labmaker_test`.
   - Conferir a segunda trava de `tests/conftest.py`: `last_value` de `planos_aula_id_seq` estritamente maior que `MAX(id)` de `planos_aula` (caso contrário a sessão de testes aborta).
3. **Arquivos de env fora do repositório**:
   - Gravar `/home/armando/.labmaker-test.env` e `/home/armando/.labmaker-src.env` com `chmod 600`, ambos com o mesmo `DATABASE_URL` apontando para `db:5432/labmaker_test`.
   - Para provar que são idênticos sem vazar a senha, comparar por hash (`sha256sum`) — nunca exibir o conteúdo.
4. **Validação**:
   - Rodar `tests/test_trava_banco.py` no container efêmero (`armando-api:deploy-v8.1`) usando `--env-file /home/armando/.labmaker-test.env` e `-v /home/armando/.labmaker-src.env:/src/.env:ro`.
   - Confirmar que produção não foi tocada e registrar/atualizar a pendência no vault.

## Verificação obrigatória de importador/CLI

1. **Exit code real, sem pipe.** `$(cmd | tail)` devolve o status do `tail`.
   Rode `cmd > /tmp/out.log 2>&1; echo $?` e só depois leia o log.
2. Primeira execução: contagens esperadas (`inseridos`/`invalidos`) e **exit 1**
   quando houver linha inválida — mesmo com o resto gravado.
3. Segunda execução do mesmo arquivo: `ja_existia = N`, nenhuma duplicata
   (`select count(*)`), exit idem.
4. `--dry-run`: relatório igual, banco inalterado — provar com `SELECT` do
   estado (ex.: uma linha inativada continua `ativo=false` depois do dry-run).
5. Reativação: inativar uma linha, rodar de novo, conferir `ativo=true`.
6. Normalização: nome com espaços/tabs extras entra na forma canônica.
7. Limpar o que o teste criou (`DELETE` restrito à turma de fixture) e conferir
   a contagem final — banco de teste limpo é parte do aceite.

## Anti-padrões que reprovam a entrega

- **Fallback para o `.env` de produção.** Script que faz `chdir` para o repo de
  produção e `load_dotenv(".env")` quando `DATABASE_URL` está ausente roda contra
  o banco real sem avisar ninguém. Exigir `DATABASE_URL` explícita ou guarda
  visível (eco do nome do banco + `--permitir-producao` para banco de produção).
- **`EXCEPTION WHEN insufficient_privilege THEN RAISE NOTICE`.** Migração que
  “passa” sem criar FK/constraint por falta de privilégio deixa o schema
  divergente entre ambientes, em silêncio. Aplicar como dono (`admin`) e provar
  que o objeto existe depois.
- **Constraint que só nasce com a tabela.** `CREATE TABLE IF NOT EXISTS (...
  CONSTRAINT ...)` não adiciona a constraint numa tabela preexistente — é
  preciso `ALTER TABLE ... ADD CONSTRAINT` guardado por `pg_constraint`, e
  conferir `pg_constraint` / `pg_indexes` após aplicar.
- **UNIQUE que depende dos dados existentes.** `UNIQUE(turma_id, nome)` falha se
  já houver duplicata; rodar o `SELECT` de duplicatas **antes** de aplicar em
  produção, não depois do deploy.
- **Cleanup amplo.** Teste que apaga com `DELETE FROM tabela` genérico limpa
  dados alheios; restringir por turma/prefixo dedicado e em `finally`.
- **Teste que prova ausência de env depende de onde roda.** O gate monta
  `/home/armando/.labmaker-src.env` como `/src/.env`; logo, um teste que apaga
  `DATABASE_URL` do ambiente ainda encontra DSN no `.env` do repo montado e falha
  só no gate (passa na máquina do autor). Para provar "sem DSN, aborta", copiar o
  script para um repo falso em `tmp_path` **sem** `.env` e rodar a cópia.
- **CSV com aspas.** Importador simples não cobre separador dentro de campo
  citado: registrar como limitação conhecida e recusar linha em vez de gravar
  nome truncado.
