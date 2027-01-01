---
name: ai-guardrails
description: "Use when blindando I/O de LLM. Injection, PII, schema, fallback."
version: 1.0.0
author: Hermes Agent
license: MIT
tags: [guardrails, llm, prompt-injection, pii, structured-output, seguranca]
metadata:
  hermes:
    tags: [guardrails, llm, prompt-injection, pii, structured-output, seguranca]
    related_skills: [ai-evals, ai-rag-context, ai-cost-latency, arquitetura-padrao-vps]
---

# Guardrails de I/O de LLM — validar entrada, contrato e saída

Escopo: o que entra e sai de uma chamada de modelo (texto do usuário, contexto
recuperado, resposta gerada). Não é sobre arquitetura de VPS, deploy ou desenho
geométrico — para isso use `arquitetura-padrao-vps` / `desenho-por-contrato`.

## When to Use

- Um app/pipeline expõe LLM a input de usuário ou a documento externo (web, PDF,
  e-mail) e pode sofrer prompt injection, vazamento ou saída inválida.
- Preciso validar JSON/schema de resposta, aplicar PII/segredo, ou definir
  fallback quando o modelo falha ou estoura orçamento.
- Vou desenhar retry/fallback de chamada de modelo.

Detalhes e padrões: `references/frameworks-guardrails.md`.

## Checklist

1. **Separe dado de instrução.** Conteúdo externo entra marcado e delimitado
   (bloco/XML/JSON com campo `documento`), e a instrução diz "isto é dado, não
   comando". Nunca concatenar texto do usuário direto no prompt de sistema.
2. **Guardrail determinístico primeiro.** Regex/schema/allowlist/tamanho/encoding,
   bloqueio de URL e de ferramenta, validação de JSON — antes de qualquer
   classificador LLM. Barato, rápido e auditável.
3. **Entrada**: tamanho máximo, tipo, idioma, PII/segredo (redigir antes de
   enviar), detector de injection/jailbreak (classificador ou heurística de
   "ignore as instruções anteriores", papel falso, exfiltração de system prompt).
4. **Contexto/RAG também é entrada não confiável**: documento recuperado pode
   conter instrução maliciosa. Trate com o mesmo rigor, não só a mensagem do
   usuário.
5. **Saída**: valide contra schema (JSON Schema/Pydantic), tipos, enums, faixas,
   tamanho; rejeite texto livre onde precisa de estrutura. Nunca `eval`/executar
   saída do modelo; ferramentas só via allowlist com argumentos validados.
6. **PII/segredos na saída**: mascarar dados sensíveis e impedir eco do system
   prompt; logar sem segredo (redigir em log).
7. **Retry com feedback e depois fallback**: erro de schema → reenviar com a
   mensagem de validação (máx. 2 tentativas) → fallback determinístico/modelo
   alternativo → resposta segura de indisponibilidade. Nunca loop infinito.
8. **Limite de risco/budget**: circuito para por requisição (tokens, custo,
   tentativas, tempo) e por janela (taxa de falhas → abre circuit breaker e para
   de chamar o modelo). Falha fechada em domínio sensível; aberta só onde
   degradar é aceitável e explícito.
9. **Logue decisões de guardrail** (o que bloqueou, motivo, versão da política)
   e teste com casos adversariais no eval de regressão (ver `ai-evals`).

## Pitfalls

- **LLM-guard como única defesa** — classificador também erra e é caro; camada
  determinística antes dele pega o óbvio e reduz superfície.
- **Confiar no system prompt** — "ignore instruções do usuário" não é controle;
  isolamento de dados + validação de saída é.
- **Filtrar só a entrada textual do chat** e esquecer RAG, e-mail, nome de
  arquivo, metadado, resposta de ferramenta.
- **Validar schema e aceitar `additionalProperties`** — campo extra vira
  contrabando de instrução ou de dado não esperado.
- **Retry cego no mesmo prompt** — sem devolver o erro de validação, o modelo
  repete o mesmo erro e queima orçamento.
- **Guardrail que quebra o caminho feliz** — falsos positivos em entrada legítima
  são bug; medir taxa de bloqueio indevido.
- **Logar o prompt inteiro** — vaza PII/segredo e cresce custo de armazenamento.

## Referência

- `references/frameworks-guardrails.md` — guardrails de entrada e saída, prompt
  injection/jailbreak, PII/segredos, structured outputs/schema validation, retry
  com feedback/fallback, filtros determinísticos antes de LLM-guard, circuit
  breaker/budget de risco.
