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
  para `openrouter:deepseek/deepseek-v4.1-flash-1017`).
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
   (`deepseek/deepseek-v4.1-flash-1017`).
4. **Último recurso:** acionar o `arquiteto` (`google/gemini-4-hydrogen`)
   apenas em falhas estruturais graves ou diagnóstico complexo.
