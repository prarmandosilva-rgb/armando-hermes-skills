---
name: revisao-independente
description: Use when finishing edits. Independent read-only review.
version: 1.0.0
---

# Revisão Independente Pós-Tarefa

Ao concluir uma tarefa que **altere** código, scripts, configuração, cron, skills ou infraestrutura, dispare um subagente isolado **antes** de encerrar a entrega. O subagente não viu a conversa, não recebe sua justificativa e atua apenas em modo leitura.

## Quando disparar

- **Obrigatório:** criação ou edição de código, scripts, `config.yaml`, `routing.json`, cron jobs, skills, serviços systemd ou infra.
- **Pular:** perguntas diretas, diagnósticos/auditorias puramente read-only, resumos de texto ou ajustes triviais de 1 linha sem impacto funcional.

## Qual modelo usar

Passe `option` **dentro de cada item de `tasks`** (`delegate_task(tasks=[{"goal": ..., "context": ..., "option": "revisor"}])`), nunca como parâmetro de topo de `delegate_task` — o parâmetro no nível raiz é ignorado com `_warning` e o subagente cai no modelo padrão.

- **Padrão:** `option: "revisor"` (`z-ai/glm-5.3-flash` — mais barato e com cobertura muito superior ao `flash-lite`; reserva: `deepseek/deepseek-v4.1-flash-1214`).
- **Escalar para `option: "arquiteto"` (`google/gemini-helium`):** tarefas pesadas, segurança crítica, migrações de banco, alterações em produção ou mudanças de arquitetura.

## Como montar o pedido ao revisor (sem viés)

Passe **apenas evidência crua** em `context`:
- Objetivo original do usuário (em 1–2 frases).
- Lista exata de arquivos criados/alterados.
- `git diff` / `git show` ou trechos reais modificados.
- Saídas reais dos comandos de teste executados (com `exit code` e escopo exato — ex.: `git diff --check -- <arquivo>`, sem generalizar como checagem global se o repo tiver `M` preexistentes).

**Proibido enviar:** sua narrativa de por que escolheu determinada solução, autoelogios ou suposições de que "está tudo certo".

## Checklist mínimo no `goal` do revisor

1. Bugs funcionais, edge cases e caminhos de erro silenciosos.
2. Coerência entre logs/`print`, `stderr` e `exit code`.
3. Segredos ou credenciais expostos (arquivos ou logs).
4. Regressões ou efeitos colaterais fora do escopo pedido.
5. O que **não** foi testado de verdade (ou está com teste fraco).

## Formato de saída exigido (read-only)

O revisor **nunca** edita, apaga ou faz commit/push. Ele devolve apenas:
- **Veredito:** `Aprovado` | `Aprovado com ressalvas` | `Reprovado`
- **Achados:** lista objetiva com `arquivo:linha`, impacto e evidência.
- **Plano (antes / depois):** correções propostas para aprovação do usuário.
- **Não verificado:** lacunas reais de teste.

## Fechamento com o usuário

Ao receber o parecer do revisor:
1. **Confira achados factuais** (ex.: "arquivo não existe", "linha X faz Y", "serviço parado") direto no disco/terminal antes de repassar — modelos baratos podem gerar falsos positivos.
2. **Falha de suíte não é regressão até ser comparada com o branch base.** Ver N
   erros na suíte inteira não prova que a sua mudança os causou: rode os mesmos
   arquivos/casos no branch base (`main`) e confirme que o erro é **idêntico e
   pré-existente** (ex.: `psycopg2 InsufficientPrivilege: must be owner of table`
   no banco de teste) antes de reportá-lo como regressão. Só o delta conta; o
   resto vai no parecer como "pré-existente, verificado no base".
3. Repasse os achados verificados com honestidade (separando falsos positivos descartados e sem suavizar falhas reais).
4. Aguarde aprovação explícita antes de aplicar qualquer correção sugerida.
5. **Push após retorno assíncrono:** o turno aberto pelo callback de uma delegação em background é tratado como *unattended* e bloqueia `git push` na branch padrão (`main`/`master`). Se já houver aprovação, faça apenas o commit local, **não** contorne o bloqueio e peça um turno direto do usuário para executar o push.
