---
name: superpowers
description: Use when planning features. Brainstorm, plan, TDD, subagents.
---

# Superpowers

Fluxo de trabalho composto por "superpoderes" reutilizáveis: pensar antes de
codar, planejar em etapas verificáveis e executar com agentes paralelos.

## Ciclo

1. **Brainstorm** — enuncie o problema em 3 frases, liste 3 abordagens, escolha
   uma e registre os trade-offs. Não escreva código nesta fase.
2. **Plan** — quebre em tarefas de 15–30 min, cada uma com critério de aceite
   verificável por comando. Uma tarefa sem verificação é uma intenção, não um item.
3. **TDD** — RED (teste falhando), GREEN (mínimo para passar), REFACTOR. Nunca
   escreva implementação antes do teste.
4. **Execute** — tarefas independentes podem ir em subagentes paralelos; tarefas
   que tocam o mesmo arquivo ficam em série.
5. **Review** — releia o diff como revisor hostil: o que quebra? o que falta?
6. **Ship** — só depois de testes verdes e diff conferido.

## Regras de plano

- Cada tarefa declara arquivos que vai tocar.
- Nada de "refatorar depois" dentro de uma tarefa de feature.
- Se o plano tem mais de 8 tarefas, o escopo está grande: corte.

## Anti-padrões

- Pular o brainstorm porque "é óbvio".
- Escrever o plano depois do código para justificá-lo.
- Deixar o subagente decidir escopo de produto.
