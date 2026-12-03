# Modelo auxiliar por tarefa (v0.23.4)

O Hermes tem modelos auxiliares nativos: `auxiliary.<tarefa>.provider` / `.model`
no `config.yaml`, com `model.default` seguindo o principal. Tarefas válidas:
`vision`, `compression`, `approval`, `review`, `mcp`, `title_generation`,
`memory_query_rewrite`, `tts_audio_tags`, `voice_chat`, `triage_specifier`,
`kanban_decomposer`, `profile_describer`, `goal_judge`, `group_router`, `curator`,
`monitor`. `web_extract` e `background_review` aparecem em comentários do config
mas **não existem** nesta versão — chave inventada é aceita com aviso e ignorada.

Configuração em uso (modelo fixo e barato: $0,051/M prompt, $0,567/M completion):

```yaml
auxiliary:
  title_generation:
    provider: "openrouter"
    model: "deepseek/deepseek-v4.1-flash"
    reasoning_effort: "none"
  triage_specifier:
    provider: "openrouter"
    model: "deepseek/deepseek-v4.1-flash"
    reasoning_effort: "none"
  memory_query_rewrite:
    provider: "openrouter"
    model: "deepseek/deepseek-v4.1-flash"
```

## Lições que custaram teste real

- **`reasoning_effort: none` é obrigatório** com modelo de raciocínio. Sem isso o
  deepseek-flash gastou 300 tokens de reasoning para responder "P1", devolveu
  `finish_reason: length` com conteúdo vazio e custou ~$1,7e-4; com `none`:
  resposta correta, 0 tokens de reasoning, ~$4,5e-6 (~38×). `memory_query_rewrite`
  é a única tarefa que não aceita a chave.
- **`typesafe/jev-1.14` não existe** no catálogo do OpenRouter (476 modelos
  conferidos). O único `typesafe` é `jev-router`: 1M contexto, multimodal, preço
  **variável** (`pricing.prompt = -1`) porque roteia para outro modelo — testado
  escolhendo `google/gemini-4-hydrogen`. Não serve como auxiliar: fatura
  imprevisível.
- **Testar o modelo antes de confiar no id.** `GET https://openrouter.ai/api/v1/models`
  lista 476 modelos: conferir existência e preço fixo antes de gravar no config;
  chamada de teste com `max_tokens` pequeno revela se o modelo pensa demais.

## Chamada avulsa (classificar/pesar sem mexer no config)

O endpoint é o mesmo de chat completions do OpenRouter, autenticado por
`Authorization: Bearer $OPENROUTER_API_KEY`. Payload mínimo que funciona com
modelo de raciocínio:

```json
{"model": "deepseek/deepseek-v4.1-flash", "max_tokens": 300,
 "reasoning": {"effort": "none"},
 "messages": [{"role": "user", "content": "Classifique como P0/P1/P2: ..."}]}
```

Ler a chave de variável de ambiente do processo ou do `.env` do Hermes; nunca
ecoar a chave em log, resposta ou arquivo do repo.
