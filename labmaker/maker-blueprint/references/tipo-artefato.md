# `produto_final.tipo_artefato` — contrato do tipo de artefato

O tipo decide **qual desenho a prancha gera**. Por isso ele é campo fechado na
SD, não interpretação na hora de desenhar.

## Valores e o que cada um obriga

| valor | definição | materiais coerentes | página 2 |
|---|---|---|---|
| `recipiente` | corpo com volume interno que recebe, contém ou separa material | tubo/cano PVC, garrafa, caixa d'água, proveta | corte com níveis |
| `eletronico` | sente e reage: sensor e/ou controlador, devolve leitura ou acionamento | Arduino/ESP, sensor, protoboard, jumpers, atuador | esquema de ligação |
| `estrutura` | arranjo físico que apoia, sustenta, transporta ou demonstra movimento | MDF, madeira, papelão, fixação | vista montada |

Regras que o prompt de SD impõe (regra 13 do `plano_system`):

- um valor só — proibido "ou", "e/ou", "híbrido";
- coerência com `materiais`;
- quando o tema admitir duas entregas, vale a versão **física**; digital é apoio;
- produto intangível (só relatório, só app) exige declarar o artefato físico que
  o acompanha.

## Hierarquia de leitura no código

1. `produto_final.tipo_artefato` (campo) — `definicao.tipo_declarado()`
2. texto de `produto_final.descricao` + `formato` — `definicao.tipo_pelo_produto_final()`
3. eletrônica nos materiais → `eletronico`
4. tubo/cano/PVC → `recipiente`
5. resto → `estrutura`

Quando o modelo omite o campo, `_garantir_tipo_artefato()` (em `app/main.py`)
deriva pelo texto e grava `produto_final.tipo_artefato_origem = "derivado"`. Nunca
sobrescreve valor inválido — isso é trabalho do retry, senão o erro fica mascarado.

## Auditar o contrato em SDs reais

A imagem `armando-api` copia só `app/` e `llm.py` (cwd `/app`, sem `tests/`, sem
`pytest`), e o `.env` de produção não é lido por `docker run` direto. Rodar via
compose e montar o script:

```bash
cd /home/armando/backend
docker compose -f infra/docker-compose.yml --env-file .env run --rm --no-deps \
  -e PYTHONPATH=/app -v /home/armando/backend/tests/auditar_v9.py:/tmp/auditar_v9.py \
  api python /tmp/auditar_v9.py
```

O script **tem de stubbar a persistência** para não gravar SD de teste no banco de
produção: `import app.main as m; m._salvar_plano = lambda *a, **k: 0`.

O que conferir em cada SD gerada, além do tipo presente:

- `_validar_tipo_artefato(plano)` vazio (sem ambiguidade, sem valor fora do enum);
- `_aviso` sem `BLOQUEANTE`;
- **coerência com a lista de materiais** — é o teste que pega tipo trocado:
  `eletronico` sem Arduino/sensor na lista está errado, mesmo com o campo válido.

## O que já se sabe e não se deve reinterpretar

- O tipo garante **coerência interna** da SD, não repetibilidade: a mesma temática
  gerada duas vezes pode sair `eletronico` numa e `estrutura` na outra, porque a
  âncora sorteada muda e a SD inteira muda. Em cada uma, o tipo bate com os
  materiais — é isso que se audita.
- SDs antigas (sem o campo) nunca ficam sem tipo: caem na leitura de texto e, se o
  texto não decide, na heurística de materiais.
- A distribuição de `formato` nas SDs antigas é dominada por "protótipo" (a maioria),
  que não distingue os três tipos — por isso o campo estruturado, e por isso ler o
  texto sozinho acerta ~75% e erra o resto.
