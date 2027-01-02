# Produção: idempotência, resiliência, authz e dados

Base: *Designing Data-Intensive Applications* (Kleppmann) — consistência e
entrega de eventos; *Release It!* (Nygard) — timeouts, circuit breaker,
bulkheads, fail fast; *API Security in Action* (Madden) — autorização por
objeto e sessões; *SQL Performance Explained* (Winand) — índices, B-tree,
prefixo à esquerda.

Regra geral: webhook e job são **at-least-once**; a aplicação precisa ser
**idempotente** para virar effectively-once.

## 1. Idempotência em webhooks e jobs

- **Chave de idempotência persistida**: gravar `(provider, event_id)` em tabela
  com `UNIQUE` antes de executar qualquer efeito. Inserir primeiro, processar
  depois: se o `INSERT` colidir, responder `200` e sair.
- **Sem `event_id` confiável** (ex.: webhook sem header), derivar hash
  determinístico do corpo bruto + timestamp + tipo — nunca do corpo já parseado.
- **Efeito e marca de dedupe na mesma transação** quando possível
  (`UPDATE jobs SET status='done' WHERE id=... AND status='pending'`, checar
  `rowcount`). Sem isso, crash entre efeito e marca reprocessa.
- **Resposta 2xx só depois de confirmar o efeito**; 5xx/429 faz o provedor
  retentar. Nunca devolver 200 antes de validar assinatura.
- **Jobs de fila**: `job_id` único por item; worker trava com
  `SELECT ... FOR UPDATE SKIP LOCKED` e libera lock só no commit.
- **Operação idempotente por natureza** (ex.: `SET status='paid'`, não
  `INCREMENT`) quando não houver tabela de dedupe.
- **Pitfall**: dedupe só em memória/cache expira no restart ou no TTL e o
  provedor reapresenta o evento horas depois. Outro: marcar "processado" antes
  do efeito e perder o evento em silêncio.
- **Testar**: replay do mesmo evento 2x → efeito ocorre 1x; matar o worker entre
  efeito e commit → retry não duplica; `event_id` repetido com payload diferente
  → rejeitar com 409/200 sem executar.

## 2. Resiliência: timeout, backoff, breaker, bulkhead

- **Todo I/O tem timeout explícito** (`connect` e `read`/total). Padrão de
  referência: `35s` por tentativa em chamada de LLM, `1` retry; banco:
  `statement_timeout` e `lock_timeout` ao nível de sessão.
- **Backoff exponencial com jitter** (`base * 2**n`, teto, `random.uniform(0, cap)`)
  e limite de tentativas. Retry sem jitter sincroniza clients e afoga o serviço.
- **Só retentar o que é seguro**: GET/idempotente ou com chave de idempotência
  (§1). Não retentar `400/401/403/422`; retentar `429/5xx` respeitando
  `Retry-After`.
- **Circuit breaker** por dependência: estados fechado → aberto (após N falhas
  em janela) → meio-aberto (1 sonda). Aberto = falhar rápido com erro tratado,
  não enfileirar thread.
- **Bulkhead**: pool/limite separado por dependência (ex.: chamadas de LLM não
  compartilham pool com Postgres); sem isso uma dependência lenta consome todos
  os workers.
- **Fail fast na borda**: validar payload/schema antes de chamar qualquer
  serviço; rejeitar cedo é mais barato que timeout.
- **Pitfall**: retry em POST sem idempotência duplica efeito; breaker com
  contador global por processo mascara falha por host; timeout ausente no
  cliente deixa o request vivo para sempre.
- **Testar**: servidor de teste com latência/erro injetado — assert que o
  cliente corta no timeout, respeita o teto de tentativas, abre o breaker e
  falha rápido sem tocar a dependência; verificar jitter (duas execuções não
  coincidem).

## 3. Segurança de API: BOLA/IDOR

- **Toda rota por usuário/escola filtra pelo dono no SQL**, não no if do
  handler: `WHERE id = :id AND escola_id = :escola_id AND user_id = :uid`.
  `rowcount == 0` → `404` (não `403`, para não vazar existência).
- **`escola_id`/`user_id` vêm da sessão/token**, nunca do path, query ou body.
  Rejeitar `400` se o cliente tentar sobrescrever.
- **Autorização por objeto é função**, não checagem espalhada: um helper
  (`pode_acessar(user, obj)`) chamado em todo handler; rotas dinâmicas validadas
  em um só lugar (middleware/dependency).
- **IDs opacos** (UUID) ou sequenciais? Nunca confiar em IDs pequenos como
  barreira — o controle é o filtro, não o formato.
- **Listagens**: escopo obrigatório (`WHERE escola_id = :e`) mesmo quando a
  rota é "minhas coisas"; paginação não pode aceitar filtro arbitrário.
- **BOLA em escrita**: `UPDATE/DELETE` também filtram pelo dono e verificam
  `rowcount`; nunca `UPDATE ... WHERE id = :id` sem o escopo.
- **Pitfall**: checar `obj.user_id == user.id` depois de carregar por `id` —
  funciona, mas é esquecível e não custa nada; filtro no `WHERE` é padrão.
  Outro: confiar no `escola_id` do payload.
- **Testar**: com dois usuários A/B e duas escolas, B tentando ler/editar/criar
  em objeto de A → 404; listar sem filtro → nada de A; token de A com
  `escola_id` de B no body → 400.

## 4. Postgres: índices compostos

- **Regra do prefixo mais à esquerda**: `INDEX (escola_id, created_at, id)`
  serve consultas por `escola_id`, por `(escola_id, created_at)` e por
  `(escola_id, created_at, id)`; **não** serve só `created_at`. Coloque a
  primeira coluna do `WHERE` mais seletivo primeiro (igualdade antes de faixa).
- **Ordem**: colunas de igualdade primeiro, depois a de ordenação/faixa;
  `ORDER BY` pode entrar no índice para evitar sort.
- **Covering index**: `INCLUDE (colunas)` (ou colunas no próprio índice) para
  `Index Only Scan`; confirme com `EXPLAIN (ANALYZE, BUFFERS)` que o plano
  mostra `Index Only Scan` e `Heap Fetches: 0` após `VACUUM`.
- **Cuidado com wildcard à esquerda** (`LIKE '%x'`) e função em coluna
  (`lower(email)`): quebram o índice — crie índice expressão/like-pattern.
- **Parcial** para status/cursor: `WHERE deleted_at IS NULL` ou
  `WHERE status = 'pending'` mantém o índice pequeno.
- **Pitfall**: índice em coluna única `created_at` "porque sempre ordena";
  índice `(a, b)` esperando cobrir `WHERE b = ...`. `ANALYZE` desatualizado
  faz o planner ignorar índice bom.
- **Testar**: `EXPLAIN (ANALYZE, BUFFERS)` nas queries reais por rota —
  `Seq Scan` em tabela grande é falha de review; `Index Scan` com filtro no
  prefixo confirmado.

## 5. N+1: detecção, eager loading e batch

- **Detecção**: logar/contar queries por request (middleware ou `pg_stat_statements`);
  sinal clássico = `1 + N` queries idênticas variando um id. Teste de
  regressão: assert `contador_de_queries <= k`.
- **Eager loading** (`JOIN`/`PRELOAD`/`select_related`/`joinedload`), nunca
  lazy dentro de loop; em ORM, `IN (...)` (batch) para a relação.
- **JOIN** quando precisa filtrar/ordenar pelo relacionado; **preload** quando
  são coleções grandes (evita linha explosiva).
- **Agregação no banco** (`COUNT`/`SUM`/`GROUP BY`) em vez de trazer N linhas
  para somar em Python.
- **Pitfall**: `for escola in escolas: escola.alunos` (N+1 puro); ORM que
  recarrega relação em `__repr__`; paginação que executa 1 count + 1 select
  por item.
- **Testar**: instrumentar o driver e falhar o teste se o número de queries
  passar do esperado; com conjunto de 20 itens, o número deve ser constante.

## 6. Migrações seguras

- **Expand/contract** em duas ou mais releases:
  1. Expand: criar coluna/tabela/índice **nullable** e compatível; código lê
     os dois.
  2. Migrar/backfill dados.
  3. Contract: trocar leitura para o novo, depois remover o antigo.
- **Backfill em lote** com cursor (`WHERE id > last AND id <= last+1000`),
  pequeno e repetível; nunca `UPDATE` de tabela inteira numa transação longa —
  segura locks e incha WAL.
- **`CREATE INDEX CONCURRENTLY`** fora de transação (`CREATE INDEX` normal
  bloqueia escritas); `DROP INDEX CONCURRENTLY` idem. Em SQLAlchemy/Alembic,
  marcar `op.create_index(..., postgresql_concurrently=True)` e `autocommit`.
- **`ADD COLUMN` com default** em PG 11+ é seguro; `ALTER TYPE` e `SET NOT NULL`
  exigem backfill antes. `ADD CONSTRAINT ... NOT VALID` + `VALIDATE CONSTRAINT`
  depois.
- **Compatibilidade para trás**: deploy do código novo antes do contract;
  nunca renomear coluna em uso no mesmo release.
- **Pitfall**: migração que roda `CREATE INDEX` em tabela grande no meio do
  horário; backfill em um único `UPDATE` estourando `lock_timeout`; rollback
  de migração não testado.
- **Testar**: rodar migração contra cópia com dados representativos, medir
  duração e locks (`pg_locks`), e executar expand → backfill → app novo →
  contract em sequência.

## 7. Checklist de revisão de PR (backend)

1. Webhook/job tem chave de idempotência persistida e reexecução é segura?
2. Todo I/O externo tem timeout explícito; retry tem backoff+jitter e teto?
3. Dependência externa lenta é isolada (breaker/bulkhead) e falha rápido?
4. Toda rota por usuário/escola filtra pelo dono no SQL e devolve 404?
5. `escola_id`/`user_id` vêm só da sessão; nunca do body/path?
6. Queries novas têm índice compatível (prefixo mais à esquerda) e `EXPLAIN`?
7. Não há N+1 (queries por request constantes, batch/join onde precisa)?
8. Migração é expand/contract, backfill em lote, índice `CONCURRENTLY`?
9. Testes cobrem replay de webhook, acesso cruzado A→B e plano de query?
10. Nada de segredo, PII ou token em log/trace/erro.
