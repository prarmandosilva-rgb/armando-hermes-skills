# Publicar a prancha no portal (LabMaker) e verificar no ar

Vale para qualquer feature do LabMaker atrás de flag, não só a prancha.

## 1. Gate antes de qualquer merge

```bash
~/.local/bin/labmaker-gate.sh <branch> --pytest-alvo "tests/<alvo>"
```

Rode primeiro só nos testes novos (segundos) e depois a suíte inteira. A suíte
do LabMaker **já tem falhas antigas** (ordem de testes polui estado). Antes de
chamar de regressão, rode a mesma suíte no HEAD intocado e compare: se as
mesmas falhas aparecem lá, não são suas.

## 2. Merge e build

```bash
cd /home/armando/backend            # branch deploy-v8.1
git merge --ff-only <branch>        # a feature branch sai do HEAD de produção
docker compose -f infra/docker-compose.yml --env-file .env build api frontend
```

O `--env-file .env` **é obrigatório**: o compose vive em `infra/`, mas as
variáveis (`POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB`) estão no `.env`
da raiz. Sem ele o build morre com "required variable ... is missing a value".

## 3. Ligar a flag e subir

Edite `backend/.env` por script Python (nunca imprima o arquivo — ele tem
segredos): acrescente/atualize `PRANCHA_V2=on` e `PRANCHA_VISAO=on`.

```bash
docker compose -f infra/docker-compose.yml --env-file .env up -d api frontend
docker exec labmaker_api printenv PRANCHA_V2
```

## 4. Verificar de verdade (não só o container Up)

```bash
docker exec labmaker_api python -c "import urllib.request; print(urllib.request.urlopen('http://localhost:8000/api/sd/prancha/status', timeout=10).read().decode())"
```

Depois gere uma prancha real e conte os SVGs no corpo (a rota devolve HTML com
duas páginas):

```bash
docker exec labmaker_api python -c "
import urllib.request
req=urllib.request.Request('http://localhost:8000/api/sd/<id>/prancha/auto', headers={'cf-access-authenticated-user-email':'<email>'})
r=urllib.request.urlopen(req, timeout=180); corpo=r.read().decode()
print(r.status, corpo.count('<svg'), len(corpo))"
```

Esperado: `200`, `2` SVGs. Com a validação visual ligada a chamada leva 10–20 s
e pode devolver **422** com a lista de defeitos — isso é o comportamento
projetado, não erro de deploy.

## 5. Conferir a UI sem tocar em produção

Para provar que o botão aparece e funciona com a flag ligada, monte uma stack de
preview isolada (mesmo banco, porta própria) e derrube depois:

1. `docker build -t <img-preview> frontend/`
2. copie o `nginx.conf` trocando o upstream para o nome do container de preview
3. suba a API de preview montando o worktree em `/app`, com `PRANCHA_V2=on` e
   `DATABASE_URL` montada a partir do `.env` (a app exige a URL completa)
4. Playwright com o header `cf-access-authenticated-user-email` — o portal
autentica por header, não por senha
5. clique no botão com `ctx.expect_page()` e confirme a nova aba com 2 SVGs
6. `docker rm -f` nos containers de preview

**Iniciar servidor em primeiro plano é bloqueado pela ferramenta de terminal.**
Escreva um `.sh` com os `docker run -d` e execute `bash /tmp/start_preview.sh` —
o script roda em segundos e os containers ficam em background.

## 6. Rollback

`PRANCHA_V2=off` no `.env` + `docker compose ... up -d api`. O botão desaparece
sozinho (a UI consulta o status), sem reverter código nem rebuildar frontend.
