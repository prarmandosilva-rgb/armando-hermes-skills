# Contrato de execução para subagente (LabMaker)

Copie e preencha antes de chamar `delegate_task`. O filho não pergunta nada:
contrato vago vira execução errada silenciosa.

```
OBJETIVO: <uma frase, com o comportamento final esperado>

ONDE EDITAR (e só onde):
- /home/armando/labmaker-worktrees/<branch>/<arquivo:linhas>
- NUNCA /home/armando/backend (é a produção)

O QUE FAZER:
1. <passo verificável>
2. <passo verificável>

CASOS DE BORDA OBRIGATÓRIOS:
- <vazio / múltiplos / ausente / texto já correto>

PROIBIDO:
- git add, git commit, git push, git checkout de outra branch
- docker (build, run, compose), npm install, deploy
- editar .env, config.yaml, ~/.hermes/**, TODO/MEMORY/HANDOFF
- rodar pytest ou build (o gate é do pai)

ESTILO:
- diff mínimo; manter assinatura pública; comentário curto em pt-BR se a regra
  não for óbvia; sem dependência nova

ENTREGAR:
- o trecho final alterado
- o diff do arquivo (git diff -- <arquivo>)
- o que NÃO foi possível fazer, sem inventar resultado
```

Depois que o filho volta, o pai faz, nesta ordem: `git -C <worktree> diff` →
`labmaker-gate.sh <branch>` → QA visual se houver UI → parecer. Nunca aceitar o
resumo do filho como evidência do diff.
