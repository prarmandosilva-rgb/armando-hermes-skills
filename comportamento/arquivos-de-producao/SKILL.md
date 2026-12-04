---
name: arquivos-de-producao
description: "Use when teste precisa de arquivo de produção."
version: 1.0.0
author: Hermes Agent
license: MIT
tags: [producao, env, secrets, docker, mount]
metadata:
  hermes:
    tags: [producao, env, secrets, docker, mount]
    related_skills: [labmaker-ops]
---

# Arquivos de produção — stub, backup, restauração

## When to Use

- Um comando de teste precisa de um arquivo que TAMBÉM existe em produção
  (`.env`, credenciais, config) para satisfazer mount, `--env-file` ou import.
- Vou rodar container, script ou gate apontando para diretório de produção.
- Um arquivo de configuração de produção sumiu ou está inconsistente com o
  processo que está no ar.

## A regra que evita o acidente

**Nunca crie nem apague arquivo dentro do diretório de produção para satisfazer
um teste.** O par que apaga produção é sempre o mesmo: `touch <arquivo>` para o
mount não falhar e `rm -f <arquivo>` na limpeza — quando o arquivo já existia
com credenciais, o `touch` não faz nada e o `rm` apaga o original. Nenhum erro,
nenhum aviso, e o comando termina com sucesso.

```bash
# errado: mexe no arquivo real
cd /projeto && touch .env && docker run -v /projeto/.env:/src/.env:ro img ... && rm -f .env

# certo: stub fora do diretório de produção
mkdir -p /tmp/mnt && touch /tmp/mnt/.env
docker run -v /tmp/mnt/.env:/src/.env:ro img ...
```

Se o caminho do repo for inevitável (ferramenta que resolve caminho fixo),
use `[ -f .env ] || touch .env` e **jamais** remova depois.

### Receita pronta (LabMaker) — use esta, não improvise

O mount de `/src/.env` aponta para o **arquivo de teste**, que já vive fora do
repo. Não há motivo nenhum para tocar em `backend/.env`:

```bash
docker run --rm --network armando_default \
  -v /home/armando/backend:/src:ro \
  -v /home/armando/.labmaker-test.env:/src/.env:ro \
  --env-file /home/armando/.labmaker-test.env \
  -w /src armando-api:deploy-v8.1 \
  sh -c "pip install -q pytest 2>/dev/null; cd /src && python -m pytest -q -p no:cacheprovider"
```

Se você se pegar digitando `touch .env` ou `rm -f .env` dentro de
`/home/armando/backend`, o comando está errado — o arquivo de produção não entra
na história.

## Restaurar arquivo de produção perdido

1. **Ache o backup mais recente** no diretório (`ls -la .env.bak.*`) e restaure
   preservando modo: `cp -p <bak> .env && chmod 600 .env`.
2. **Não confie que o backup está completo.** Compare as chaves com o arquivo de
   exemplo do projeto e com o processo em execução:
   `docker exec <container> printenv <CHAVE>` é a fonte de verdade.
3. **Escreva as chaves faltantes por script**, lendo do container e gravando no
   arquivo, sem imprimir valor nenhum em log ou resposta.
4. **Prove a igualdade, não a presença:**
   `docker run --rm --env-file .env <imagem> env` comparado ao
   `docker exec <container> env`, restrito às chaves do app.
5. **Só o restart prova.** Enquanto o container não reinicia, ele segue com o
   env antigo em memória e a produção parece intacta. Diga isso ao usuário em
   vez de declarar recuperação concluída; a verificação final é o restart com
   `health` respondendo e variáveis conferidas dentro do container.
6. **Tire um backup novo do arquivo reconstruído.**

## Pitfalls

- **Chave que o compose injeta não sumiu.** `DATABASE_URL`, `POSTGRES_*` e
  similares podem vir do compose ou de defaults do código; o arquivo de exemplo
  lista o conjunto possível, não o obrigatório. Comparar sempre com o container
  em execução.
- **`printenv` de chave inexistente devolve exit 1 e saída vazia.** Trate os
  dois casos como "não estava no container" e marque a linha no arquivo em vez
  de gravar `CHAVE=` vazio — variável vazia derruba o app de forma diferente de
  variável ausente.
- **Backup ao lado do original herda o problema.** Antes de operação em lote
  (`rm`, `sed -i`, deploy que recria volume), copie para fora do diretório.
- **Restaurar e não medir o efeito é o mesmo que não restaurar.** O parecer
  traz: qual backup, quantas chaves vieram do container, quantas ficaram sem
  valor, e a saída da comparação de env.
