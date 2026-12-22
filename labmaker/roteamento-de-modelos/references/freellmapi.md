# FreeLLMAPI (proxy local de modelos gratuitos)

Proxy/roteador OpenAI-compatível (`tashfeenahmed/freellmapi`) para usar cotas
gratuitas com **OpenCode** e **Hermes** sem alterar a configuração principal do
OpenRouter.

## Subir o serviço isolado (Docker, só localhost)

- Clonar em `/home/armando/freellmapi` e configurar `.env`:
  - `ENCRYPTION_KEY`: gerar com `openssl rand -hex 32`.
  - `PORT=3001` e `HOST_BIND=127.0.0.1` (nunca expor `0.0.0.0:3001`).
- Subir com `docker compose up -d` e validar:
  - `curl -s http://127.0.0.1:3001/api/ping` → `{"status":"ok"}`.
  - Consome ~70 MiB RAM em idle.
- Acesso ao painel a partir do PC do usuário (túnel SSH):
  ```bash
  ssh -N -L 3001:127.0.0.1:3001 armando@<ip-da-vps>
  ```
  Abrir `http://127.0.0.1:3001` (primeiro acesso pede o código exibido em
  `docker compose logs freellmapi`).

## Critério de seleção de modelos no painel

- Para **OpenCode** e **Hermes**, priorizar modelos com **Tool Calling (`tools` = Sim)**
  e **≥ 14B**; modelos sem suporte a tools falham em fluxos agênticos.
- Ordem sugerida de contas: `Google AI Studio` → `Groq` → `Cerebras` → `Mistral`
  → `NVIDIA NIM` → `OpenRouter (:free)`.

## Integração não-destrutiva

- **OpenCode (`~/.config/opencode/opencode.json`)**: entrada em
  `provider.freellmapi` (`baseURL: "http://127.0.0.1:3001/v1"`, `models.auto`)
  mantendo `openrouter` e `model` padrão intactos; validar sintaxe com
  `jq empty ~/.config/opencode/opencode.json` antes e depois. Usar sob demanda
  com `opencode run -m freellmapi/auto ...`.
- **Hermes (`~/.hermes/config.yaml`)**: não sobrescrever `model` nem a chave do
  OpenRouter; adicionar `freellmapi` em `custom_providers` e expor a rota
  `executor_free` em `delegation.backends.model_map.options` (`provider: custom`,
  `base_url: http://127.0.0.1:3001/v1`, `model: auto`, com `fallback_providers`
  para `openrouter:deepseek/deepseek-v4.1-flash-1214`).
- **Nunca colocar `freellmapi` em `~/.hermes/jev/routing.json`**: o plugin
  `hermes-jev` só troca modelo dentro da mesma conexão (`openrouter`), não troca
  de endpoint no meio do turno.

## Regra estrita de escalonamento (Nível 0 → Jev → Pago)

1. **Nível 0 (gratuito):** `executor_free` (subagente Hermes) ou
   `opencode run -m freellmapi/auto ...` (sempre em worktree para código).
   Tarefas com palavras de risco (`production`, `delete`, `drop`, `migration`,
   `security`, `deploy`) sobem direto pelo Jev e não usam o Nível 0.
2. **Portão Jev:** acompanhar execução com `jev_supervise` e validar saída com
   `jev lane step` + portão determinístico (`tools/qa.sh`, `tsc`, testes).
3. **Escalonamento após 2 falhas:** se o Nível 0 falhar 2 vezes ou estourar
   escopo, escalar primeiro para o `executor` pago
   (`deepseek/deepseek-v4.1-flash-1214`).
4. **Último recurso:** acionar o `arquiteto` (`google/gemini-helium`)
   apenas em falhas estruturais graves ou diagnóstico complexo.

## Diagnóstico read-only de modelos descontinuados (`freeapi.db`)

- O catálogo e a saúde ficam em `/app/server/data/freeapi.db` dentro do
  container `freellmapi-freellmapi-1`. Abrir sempre com `{ readonly: true }` via
  `docker exec freellmapi-freellmapi-1 node -e "..."` (`better-sqlite3`).
- Em SQLite via `better-sqlite3`, literais de texto exigem **aspas simples**
  (`'...'`); aspas duplas são tratadas como nome de coluna.
- `request_attempts` **não tem `created_at`**: para filtrar por janela de tempo,
  faça `JOIN requests r ON ra.request_id = r.id` e filtre em `r.created_at`.
- Cruzar sempre `ra.outcome = 'model_not_found'` com `models.enabled = 1`
  (`platform`, `model_id`) antes de agir: erros transitórios de `/models`,
  timeout ou 503 **não** significam descontinuação e não justificam desativar
  modelos automaticamente.
- O FreeLLMAPI já mantém estado próprio de aposentadoria em `settings`
  (`catalog_applied_version`, `catalog_applied_json`, `catalog_last_error`),
  `catalog_model_tombstones`, `model_probe_status` e
  `profile_models.disabled_by_retirement`.
- Ao adicionar checagem read-only ao script matinal (`triar_logs_matinal.py`),
  manter `exit 0` em ausência de achados ou erro transitório de consulta, para
  não disparar falsos alarmes nos chamadores (ex.: `pos-manutencao-check.sh`).
