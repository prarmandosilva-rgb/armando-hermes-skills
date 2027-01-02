---
name: arquitetura-padrao-vps
description: "Use when building any new automation, script, cron or agent profile on this VPS."
version: 1.0.0
---

# Arquitetura Padrão Obrigatória da VPS

Toda nova automação, script, cron ou perfil de agente criado nesta VPS deve seguir obrigatoriamente este padrão de custo, segurança e entrega.

## 1. Padrão de Fluxo (Custo Zero Primeiro)

1. **Portão de Triagem (Jev):**
   - Toda automação de leitura, triagem, logs ou pesquisa em lote deve passar primeiro pelo Jev (`jev ask` ou `triagem_lote.py --perfil <perfil>`) para descartar ruído antes de acionar qualquer LLM.
   - Se não houver itens suspeitos/relevantes (ex.: monitor de logs sem erros), encerrar imediatamente com saída `0` sem chamar Jev nem LLM.

2. **Execução Gratuita (`executor_free`) antes de modelo pago:**
   - Geração de texto, extração de JSON ou código mecânico deve tentar primeiro o roteador local gratuito:
     - **Endpoint:** `http://127.0.0.1:3001/v1` (`freellmapi-freellmapi-1`)
     - **Modelo:** `"auto"`
     - **Política de falha:** timeout de `35s` por tentativa com `1` retry (máx. `70s` por item).
   - **Escalonamento pago (OpenRouter):** somente após `2` falhas do `executor_free` ou quando a tarefa exigir raciocínio complexo / risco alto:
     1. `deepseek-v4.1-flash-1214`
     2. `google/gemini-helium` (ou `opus-5.5` apenas para raciocínio profundo).

## 2. Padrão de Segurança e Entrega

1. **`--dry-run` como padrão:**
   - Todo script que altera arquivos, notas, bancos ou configurações deve rodar em `--dry-run` por padrão.
   - Gravações exigem `--apply` explícito e **backup automático prévio** (ex.: `.backups/<timestamp>/` ou `scratch/*.bak`).

2. **Aprovação humana para efeitos externos:**
   - Disparos de WhatsApp, webhooks, commits/pushes ou alterações em produção exigem flag explícita (ex.: `--send`) **após** preview e aprovação humana.

3. **Isolamento de rede local:**
   - Serviços locais (APIs, bridges, roteadores) devem escutar exclusivamente em `127.0.0.1` (nunca `0.0.0.0` sem necessidade explícita).

4. **Rito obrigatório de mudança:**
   1. Auditoria somente leitura.
   2. Plano Antes / Depois apresentado ao usuário.
   3. Aprovação explícita no chat.
   4. Execução com backup prévio.
   5. Teste validado em `--dry-run` (e `curl` / `lint` quando aplicável).

5. **Segredos nunca em repositório/vault, logs ou contexto do LLM:**
   - Chaves, tokens, senhas, cartão e CPF nunca vão para o Obsidian/vault, arquivos `.md` versionáveis, logs ou chat.
   - Em fluxos zero-knowledge com cofre local (ex.: `secret-tool` / GNOME Keyring), **nunca** execute `lookup` imprimindo o valor no stdout nem repita o segredo na resposta: valide presença, tamanho ou formato dentro de um processo local emitindo apenas metadados booleanos/numéricos (ex.: `ok`, `len`).
   - **Nunca** sobrescreva uma entrada existente do cofre com valor fictício, placeholder ou adivinhado; quando um segredo estiver inválido ou truncado, peça ao usuário para atualizá-lo diretamente no cofre local (fora do chat).
  - **Loader de `.env` que perde para o ambiente herdado:** `os.environ.setdefault(k, v)` deixa um valor já presente no processo (ex.: gateway iniciado com config antiga) vencer o arquivo, e o cliente passa a falar com host/porta errados **em silêncio**. Para chaves que precisam refletir o `.env` (URL do endpoint, credencial), atribua direto (`os.environ[k] = v`) e reserve `setdefault` para defaults de verdade. Corolário: não peça restart de serviço para "recarregar env" quando o consumidor lê o `.env` sozinho — e, quando ele não lê, reinicie o gateway em shell externo, pois a env antiga fica em memória.
  - **Cofre local sem `sudo` quando `systemd-creds --user` não existe** (systemd <256) ou `--with-key=host` exigiria root: cifre cada segredo individualmente com OpenSSL (`AES-256-CBC` + `PBKDF2` com salt e iteração alta) em `~/.config/<app>/creds/<chave>.cred` modo `600`, chave mestra em arquivo `600` dentro de diretório `700`, e exponha apenas `set|get|list` — `list` mostra nome, tamanho e modo, nunca o valor. Faça o `secret_lookup` tentar primeiro `$CREDENTIALS_DIRECTORY/<chave>`: assim a migração futura para `LoadCredentialEncrypted=` não exige mexer no código.

### Automação de formulários sensíveis (fallback genérico + inspeção)

- **Resolva tudo antes de ler o cofre (tudo ou nada):** em perfis genéricos (`autocomplete="cc-*"` + labels PT-BR/EN em `main_frame` e `page.frames`), valide todos os campos obrigatórios antes de chamar `secret-tool` ou preencher qualquer input; aborte (`422`) em ausência, empate no melhor nível de prioridade ou conflito (mesmo elemento em dois campos) para impedir leitura desnecessária do cofre e vazamento no campo errado.
- **Mapeie sem mutar o DOM e preserve a allowlist:** colete elementos por `dom_index` na ordem de `querySelectorAll('input, select')` (re-localizando com `.nth(dom_index)`), separe `camelCase` antes de normalizar texto sem acentos e **nunca** relaxe `ALLOWED_HOSTS`/`https://` no servidor por causa de um perfil de fallback.
- **Separe a inspeção em modo CLI somente leitura (`--inspect-selectors`):** despache o modo de inspeção **antes** de `validate_bind()` e da leitura de token/cofre, e não converta `CHECKOUT_PORT` com `int()` no import — guarde o erro para recusar incondicionalmente em `validate_bind()` (validando `[0-9]+` ASCII sem zero à esquerda nem sinal) para não derrubar `--inspect-selectors`/`--help`. Proíba leitura de `input.value` em campos de dados, cookies ou storage (em `<input type="submit"|"button">`, `getAttribute('value')` é seguro só para o rótulo do botão).
- **Revalide o botão final antes do clique em DOM dinâmico:** ao localizar o botão por `nth(dom_index)` após a coleta dos frames, execute `wait_for(state="visible")`, confira `is_enabled()` e revalide o rótulo ao vivo (`evaluate`) contra o regex esperado imediatamente antes de `click()` — mitiga corrida de DOM entre coleta e ação.
- **Parse monetário fail-closed:** não limpe strings de preço com `re.sub(r"[^\d.,]", "", text)` — isso cola dígitos separados por letras (`"1e5"`, `"12x de R$ 9,90"`). Recuse dígitos adjacentes a letras (`[A-Za-zÀ-ÿ]\d|\d[A-Za-zÀ-ÿ]`), exija exatamente 1 token numérico sem separador inicial órfão (ex.: `".99"` não deve virar `99.0`), e use `max(values)` em todos os perfis — sobre-leitura falha de forma segura (409 acima do teto), enquanto `values[-1]` pode subestimar o total em seletores multi-linha. Quando houver etapa de pagamento/revisão, compare `total_inicial` vs `total_revisao` e exponha a divergência no alerta de aprovação humana antes do clique final.
- **Ordene diagnósticos de campos compostos do específico para o genérico:** em validade dividida (`month` + `year`), verifique ramos meio-preenchidos (`has_month and not has_year`) antes do fallback de ausência genérica para apontar exatamente qual parte faltou.
- **Teste sem segredos nem rede:** cubra o caminho de aborto com mock (provando zero chamadas a `locator()` em formulário incompleto) e, em Playwright headless sobre HTML sintético (`iframe srcdoc`), cubra validade `split` (`<select>` mês/ano), caminho feliz/ambíguo e resolução do botão final (0/2 matches → `422`, 1 match → habilitado), usando `unittest` da stdlib quando o `venv` não tiver `pytest`.

## 3. Padrão de Endurecimento para Scripts CLI e Orquestradores

Referência de orquestrador de worktree nesta VPS: `~/armando-hermes-skills/scripts/grafo_worktree.py` (stdlib pura, estado em `~/labmaker/runs/<run_id>/`, fora do git e do vault).

- **Valide IDs usados em caminhos de arquivo** com regex estrita (`^[a-zA-Z0-9_-]{1,64}$`) e verifique `target.resolve().parent == base.resolve()` antes de ler ou gravar — impede path traversal via `--run-id` ou nomes vindos de fora.
- **Sempre defina `timeout=` explícito em `subprocess.run`** ao acionar scripts/portões externos, tratando `TimeoutExpired` como falha controlada — evita travamento indefinido da fila.
- **Ao parsear saída JSON de subprocessos**, tente `json.loads(stdout.strip())` antes do fallback linha a linha — suporta JSON multi-linha indentado sem falsos erros de parsing.
- **Valide limites de retry (`>= 1`)** e declare subcomandos/flags conflitantes (ex.: `--run-id` vs `--listar`) em `argparse.add_mutually_exclusive_group(required=True)` — falha cedo com contrato claro antes de mutar estado.
- **Capture JSON ou timestamps corrompidos na leitura de estado/métricas** e devolva erro JSON com `exit 1` (ou `null` em campos derivados) — preserva o contrato machine-readable sem vazar traceback.

### Bots de aprovação humana via Telegram (`inline_keyboard`)

- **Valide `chat_id` por allowlist e `session_id` com `hmac.compare_digest`:** nunca use `!=` ao comparar o identificador vindo em `callback_data` com o da sessão aberta.
- **Desative os botões imediatamente após o primeiro clique ou `timeout`:** capture o `message_id` retornado por `sendMessage` e chame `editMessageReplyMarkup` com `reply_markup: {"inline_keyboard": []}` assim que a decisão válida chegar (ou ao expirar) — evita cliques duplicados e aprovações em sessão encerrada.
- **Trate códigos HTTP operacionais (`503`, `404`, `410`) com mensagens claras** (ex.: serviço/navegador fechado ou sessão expirada) em vez de despejar JSON cru no chat, mantendo o token fora de logs e exceções.
- **Em testes unitários do fluxo de aprovação,** cubra montagem do resumo (inclusive alerta explícito de divergência de valor e modo de pagamento), validação de `callback_data`, remoção de botões e flags de override sem usar segredos reais nem rede. Ao mockar helpers síncronos do módulo alvo, use função simples ou `MagicMock` (nunca `AsyncMock`) para reproduzir o contrato síncrono real.

### Micro-MCPs de escrita restrita e perfis isolados

- **Leia o código real do MCP e do `SOUL.md` antes de propor novas tools** — desenho baseado só em suposição perde lacunas já existentes (ex.: modo `anexar` que cria arquivo órfão ou descarta campos do frontmatter).
- **Em modo `anexar`, exija arquivo existente, rebaixe marcadores de confiança (`confiavel: false`), faça merge+dedup de metadados (`fontes`, `tags`) e use cabeçalho markdown visível** — comentário HTML fica invisível na leitura humana e criar no `anexar` esconde typos.
- **Proteja I/O de arquivos contra symlink/TOCTOU com `os.O_NOFOLLOW`, normalize `\r\n` → `\n` e limpe `.tmp` em `except` antes de `os.replace`** — evita escape da pasta permitida, quebra de frontmatter e temporários órfãos.
- **Em busca sobre notas via MCP, use correspondência literal case-insensitive (termos em AND) em vez de regex do usuário, e pule arquivos ilegíveis/acima do limite** — elimina ReDoS/erros de regex e impede que um único arquivo ruim derrube a busca.
- **Isole perfis secundários (ex.: pesquisa) por toolsets + Micro-MCP stdio, sem SSH para o notebook/produção** — tokens de bot vão direto para `.env` (`chmod 600`), nunca no chat (se vazar, rotacionar via `/revoke` e reiniciar o gateway).

## 4. Vigias, crons e alertas (padrão "agente primeiro")

Vigia que dispara alerta cru no Telegram transfere o diagnóstico para o usuário. Nesta VPS o padrão é o agente investigar e corrigir o que for seguro **antes** de falar — o usuário quer ser avisado depois, com o relatório pronto, não com o alarme.

- **O gatilho chama o agente, não o usuário.** No script do gatilho (pós-reboot, pós-manutenção, checagem periódica), rode o agente com `timeout 180 /home/armando/.local/bin/hermes -z "<prompt de diagnóstico/correção>"` e entregue o relatório com `hermes send -t telegram:<chat_id> -s "<assunto>" -f <arquivo>`. `hermes send` reusa as credenciais do gateway sem chamar LLM — é o caminho barato de um script falar no chat. Deixe o `curl` cru ao Telegram apenas como **fallback** para quando o próprio Hermes estiver fora do ar.
- **O prompt do cron precisa repetir as regras rígidas na íntegra** (nunca `sudo`, nunca excluir dados, nunca tocar banco de produção/credenciais, nunca editar `/home/armando/backend`): o subprocesso do cron não herda `SOUL.md` nem a memória da sessão, então sem isso o agente em background age como se pudesse.
- **Correção segura antes de escalar.** Autorize no prompt só recuperação reversível e idempotente (`systemctl --user restart <svc>`, `docker start <container>`), mande re-auditar em seguida e exija o desfecho na primeira linha (`ALERTA` vs `RESOLVIDO`). Risco real (sudo, exclusão, prod, credencial/custo) continua pedindo aprovação do Armando.
- **`systemctl --user` dentro de cron não herda a sessão de login.** Sem `XDG_RUNTIME_DIR`/`DBUS_SESSION_BUS_ADDRESS`, o `systemctl --user` falha e o vigia acusa serviço caído que está no ar (falso alarme). Antes de checar units no script:
  ```bash
  export XDG_RUNTIME_DIR="/run/user/$(id -u)"
  [ -S "$XDG_RUNTIME_DIR/bus" ] && export DBUS_SESSION_BUS_ADDRESS="unix:path=$XDG_RUNTIME_DIR/bus"
  ```
- **Valide o script no ambiente do cron, não na sua shell.** Rode `env -i HOME="$HOME" PATH=/usr/bin:/bin bash <script>` e confira saída e `exit code`: script que passa na shell interativa e falha sob cron quase sempre é variável de ambiente herdada (o caso do `XDG_RUNTIME_DIR` acima).
- **Gancho pós-reboot:** `@reboot sleep 90 && <script>` no crontab dá tempo dos serviços subirem antes da checagem; o script deve ser idempotente e silencioso quando está tudo `OK`.
- **Antes de alterar um cron existente, faça backup** do `jobs.json`/crontab e valide o JSON depois (`python3 -c 'import json;json.load(open("<path>"))'`): o Hermes lê o arquivo inteiro e uma vírgula a mais derruba todos os jobs.
- Para provar a **causa** de um reboot antes de virar gatilho, ver `servico-local-systemd` §14.

## Referência

- `references/producao-api-dados.md` — idempotência em webhooks/jobs,
  resiliência (timeouts, backoff+jitter, circuit breaker), BOLA/IDOR, índices
  compostos no Postgres, N+1 e migrações seguras.
