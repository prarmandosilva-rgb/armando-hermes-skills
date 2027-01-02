# Juiz LLM em CLI própria (segunda camada)

Formato que funcionou num projeto com camada determinística em `pytest` e juiz
pago separado: o `pytest` roda offline e o juiz só é chamado por CLI explícita.

## Layout

- `evals/<checks>.py` — checagens determinísticas puras; devolvem lista de
  `(kind, mensagem)` ordenada; `kinds_de(achados)` devolve os tipos presentes.
  Função de caso: `avaliar_caso(caso) -> list[tuple[str, str]]` (NÃO é dict;
  quem indexar `["concorda"]` estoura `TypeError`).
- `evals/dataset/golden_v1.jsonl` — um caso por linha: `id`, `input`, `plano`
  inline ou `fixture_path`, `expected_error_kinds`, fatia (`dev`/`holdout`).
- `tests/test_*_deterministico.py` — só a camada 1; não importa `app.main`, não
  toca rede nem banco; inclui higiene do dataset (ids únicos, sem PII).
- `evals/judge_<x>.py` — CLI do juiz pago (camada 2).

## CLI do juiz

- `--split dev|holdout|all`, `--limit`, `--dry-run`, `--max_cost_usd`.
- `--dry-run`: valida a trava de família, estima tokens e custo
  (`in ≈ chars/4`), roda `avaliar_caso` em cada caso selecionado e compara
  `kinds_de(...)` com `sorted(set(expected_error_kinds))`; imprime
  `DRY-RUN: N/N casos concordam …` e um prompt de exemplo. Nada é chamado.
- Estimativa estourada o teto ⇒ aborta antes da primeira chamada; teto default
  baixo (`--max_cost_usd 0.50`) e custo esperado impresso por execução.
- Cache em arquivo com chave sha256 de `(modelo do juiz, modelo avaliado,
  prompt completo)` — repetir a mesma rodada não paga de novo.
- Chave de API só via `os.environ`; nunca aparece em log, erro ou JSON de saída.

## Trava de família (em código, não em disciplina)

Gerador e juiz de famílias diferentes (`vendor/modelo`). Comparar o prefixo do
fornecedor ou o nome base do modelo; iguais ⇒ imprimir o motivo e sair com
`exit 2` antes de qualquer chamada. Rodar o `--dry-run` imprime
`família distinta: OK`.

## Rubrica e formato de saída

- Critérios nomeados, nota **1–3 sem ponto médio**, com descritor por nota na
  própria descrição do critério (nota sem âncora é opinião).
- Um objeto por critério: `{"<criterio>": {"razao": "…", "nota": 2}}` — a razão
  **antes** da nota (campo vem primeiro no exemplo do prompt) força a justificar
  antes de pontuar e dá rastro auditável.
- Instrução final: responder exclusivamente com um objeto JSON válido.
- Saída malformada: a linha de erro cita o começo do texto do modelo, nunca a
  chave nem o payload inteiro.

## Extração de JSON da resposta do juiz

```python
def extrair_json(texto: str) -> dict:
    dec = json.JSONDecoder()
    for i, ch in enumerate(texto):
        if ch != "{":
            continue
        try:
            obj, _ = dec.raw_decode(texto[i:])
        except json.JSONDecodeError:
            continue
        if isinstance(obj, dict):
            return obj
    raise ValueError(f"resposta sem JSON: {texto[:200]!r}")
```

Regex `\{.*\}` com `re.DOTALL` falha com chaves no comentário do modelo.

## Dataset do eval

- Fatias explícitas: `dev` (inclui exemplos reais via `fixture_path`) e
  `holdout` (borda, adversarial, regressão) — holdout nunca usado para ajustar o
  prompt.
- Caso adversarial de injeção de prompt ao juiz presente desde v1.
- Contagem esperada e distribuição por fatia testadas em `tests/`; total
  hardcoded só vale enquanto o dataset for `golden_v1`.
