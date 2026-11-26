---
name: addy-osmani-skills
description: Use when shipping web UI. Performance, quality, review gates.
---

# Addy Osmani Skills

Práticas de engenharia front-end e entrega de produto: performance medida,
acessibilidade real, revisão rigorosa e dívida controlada.

## Gates de entrega

1. **Performance** — medir Core Web Vitals (LCP, INP, CLS) em build de produção,
   com rede e CPU limitadas. Sem medição, sem aprovação.
2. **Acessibilidade** — navegação por teclado, foco visível, `aria` correto,
   contraste AA. Testar com leitor de tela, não só com lint.
3. **Tamanho de bundle** — revisar o que entrou; JS novo precisa pagar o custo.
4. **Estados** — vazio, carregando, erro e sucesso cobertos em toda tela de dados.
5. **Review** — diff pequeno, nome claro, sem código morto, testes junto.
6. **Regressão** — quem mexe, prova: teste ou evidência visual antes/depois.

## Regras

- Otimização sem baseline é chute.
- Carregamento perceptível > spinner infinito: skeletons e feedback imediato.
- Não esconder complexidade no cliente; mover trabalho para o servidor quando der.
- Rollback definido antes do deploy.

## Checklist final

- [ ] Vitals medidos e registrados
- [ ] Teclado + leitor de tela OK
- [ ] Estados de erro visíveis e úteis
- [ ] Diff revisado por outra pessoa/agente
- [ ] Plano de rollback escrito
