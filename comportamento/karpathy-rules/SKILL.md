---
name: karpathy-rules
description: Use when coding. Karpathy-style minimal, readable diffs.
---

# Karpathy Rules

Princípios de engenharia no estilo Andrej Karpathy: código simples, legível, sem
abstração prematura e com diffs pequenos que um humano consegue revisar.

## Regras

1. **Escreva o código mais simples que resolve o problema.** Nada de camadas,
   factories ou interfaces especulativas. Se você não precisa de abstração hoje,
   não crie hoje.
2. **Diff pequeno, revisável.** Se a mudança passa de ~200 linhas, provavelmente
   são duas mudanças. Separe.
3. **Legibilidade acima de esperteza.** Nome claro > comentário > truque. Um
   `for` óbvio vence comprehension aninhada de três níveis.
4. **Sem código morto.** Não deixe caminho comentado "para depois"; o git é o
   histórico.
5. **Teste o caminho feliz e o erro.** Um teste que nunca falhou não prova nada:
   verifique o RED antes do GREEN.
6. **Estado explícito.** Prefira dados simples (dict, lista, dataclass) a grafos
   de objetos mutáveis com efeitos colaterais escondidos.
7. **Dependência é dívida.** Cada biblioteca nova precisa justificar o custo de
   manutenção, segurança e tamanho de build.
8. **Meça antes de otimizar.** Sem número de baseline não existe "mais rápido".

## Checklist antes de enviar

- [ ] O diff cabe numa revisão de 10 minutos?
- [ ] Removi tudo que não é usado?
- [ ] Os nomes dizem o que a coisa é?
- [ ] Os testes cobrem o erro, não só o sucesso?
- [ ] Rodei o linter/formatter do projeto?
