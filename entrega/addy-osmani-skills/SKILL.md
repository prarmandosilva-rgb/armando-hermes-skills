---
name: addy-osmani-skills
description: Use when shipping web UI. Perf, quality, review gates.
license: MIT
---

# Addy Osmani Skills

**Fonte oficial:** https://github.com/addyosmani/agent-skills
(26 skills de engenharia de produção para agentes de código.)
Consultar sob demanda: `https://raw.githubusercontent.com/addyosmani/agent-skills/main/skills/<nome>/SKILL.md`

## Gates de entrega (regras locais)

1. **Performance** — medir Core Web Vitals em build de produção, rede e CPU limitadas.
2. **Acessibilidade** — teclado, foco visível, `aria` correto, contraste AA; testar
   com leitor de tela, não só lint.
3. **Bundle** — revisar o que entrou; JS novo precisa pagar o custo.
4. **Estados** — vazio, carregando, erro, sucesso em toda tela de dados.
5. **Review** — diff pequeno, sem código morto, teste junto.
6. **Rollback** — definido antes do deploy.

## Mapa de sub-skills

- **Planejar:** `idea-refine`, `interview-me`, `planning-and-task-breakdown`,
  `spec-driven-development`, `constraint-driven-development`, `context-engineering`
- **Escrever:** `incremental-implementation`, `source-driven-development`,
  `doubt-driven-development`, `api-and-interface-design`, `frontend-ui-engineering`
- **Verificar:** `test-driven-development`, `debugging-and-error-recovery`,
  `browser-testing-with-devtools`, `code-review-and-quality`,
  `accessibility-engineering`, `performance-optimization`, `security-and-hardening`
- **Entregar:** `ci-cd-and-automation`, `git-workflow-and-versioning`,
  `shipping-and-launch`, `observability-and-instrumentation`,
  `documentation-and-adrs`, `deprecation-and-migration`, `code-simplification`,
  `using-agent-skills`

Todos: accessibility-engineering, api-and-interface-design, browser-testing-with-devtools,
ci-cd-and-automation, code-review-and-quality, code-simplification,
constraint-driven-development, context-engineering, debugging-and-error-recovery,
deprecation-and-migration, documentation-and-adrs, doubt-driven-development,
frontend-ui-engineering, git-workflow-and-versioning, idea-refine,
incremental-implementation, interview-me, observability-and-instrumentation,
performance-optimization, planning-and-task-breakdown, security-and-hardening,
shipping-and-launch, source-driven-development, spec-driven-development,
test-driven-development, using-agent-skills

## Consulta sob demanda

```bash
curl -s https://raw.githubusercontent.com/addyosmani/agent-skills/main/skills/performance-optimization/SKILL.md
```
