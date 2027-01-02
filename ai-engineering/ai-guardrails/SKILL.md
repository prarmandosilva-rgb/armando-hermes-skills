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
- **Validação "bloqueante" que não bloqueia** — ao auditar, rastreie o destino da
  falha até o fim do caminho: se o erro termina num campo de aviso e a saída ainda
  é gravada/entregue, não há bloqueio, por mais que o rótulo diga "BLOQUEANTE".
  Audite o efeito (grava? entrega? retorna 4xx?), não o comentário.
- **Parâmetro de separação de papéis que o chamador ignora** — a função pode
  aceitar `sistema` e ainda assim o chamador concatenar system+user num só bloco e
  passar `None`. Existir na assinatura não prova uso: grep todos os chamadores
  antes de declarar a separação feita.
- **Erro do provedor ecoado na resposta HTTP** — `detail=f"... {e}"` e log de
  trecho bruto da saída (`bruto[:300]`) vazam payload/stack ao cliente e PII ao
  log. Devolva mensagem fixa + id de correlação e logue só categoria/código.
- **Corpo de erro de validação como objeto aninhado quebra o consumidor.** Quando
  a validação reprova a saída, devolva `detail` como **string formatada legível**
  (`"SD reprovada nos validadores: " + "; ".join(avisos)`), não `dict`/lista —
  consumidores como portal e n8n renderizam `[object Object]` e o operador não vê
  o motivo. O detalhe estruturado vai para o log; na resposta HTTP, uma linha
  legível basta.
- **`min_length`/`max_length` sem `strip()` deixa passar string só de espaços.**
  Campo de texto obrigatório (título, nome) precisa normalizar antes de medir
  comprimento (`field_validator(mode="before")` retornando `v.strip()`), senão
  `"   "` conta como preenchido e o schema aprova um valor vazio de fato.
- **Endurecer aviso → bloqueio derruba os testes que usavam fixture defeituosa de
  propósito.** Ao trocar "registra aviso e grava" por "bloqueia e não grava"
  (4xx sem persistir), os testes legados que alimentavam um plano-fake
  intencionalmente inválido para exercitar persistência/429 passam a falhar —
  não é regressão. Fixe-os na flag de fallback (ex.: `SD_BLOQUEAR_INVALIDA=0`)
  com o motivo no comentário, e garanta cobertura dedicada do caminho bloqueante
  (4xx e persistência não chamada). O default do bloqueio é **fechado** (corte
  seco); a flag de ambiente é só escape de emergência. Ao revisar, confirme que
  um default fechado novo não passou a quebrar testes fora do subconjunto que o
  autor rodou — rode a suíte inteira, não só os arquivos tocados.

## Auditar um pipeline que já existe

Quando o pedido é auditar (não construir), o trabalho é confirmar o **efeito** de
cada item do checklist no código real, não a presença do rótulo: percorra
entrada → montagem do prompt → chamada → parse → validação → persistência/
entrega, e para cada guardrail pergunte "isto bloqueia de fato, ou só registra?".
Delegue a varredura a um subagente read-only por área e confirme o veredito no
diff — o resumo do filho é auto-relato. Sem rodar o teste, declare o que é
análise estática e o que foi verificado em execução.

## Referência

- `references/frameworks-guardrails.md` — guardrails de entrada e saída, prompt
  injection/jailbreak, PII/segredos, structured outputs/schema validation, retry
  com feedback/fallback, filtros determinísticos antes de LLM-guard, circuit
  breaker/budget de risco.
