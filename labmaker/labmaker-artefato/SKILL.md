---
name: labmaker-artefato
description: "Definir e auditar o tipo de artefato da SD."
version: 1.0.0
author: Hermes Agent
license: MIT
tags: [labmaker, sd, produto-final, prancha, contrato]
metadata:
  hermes:
    tags: [labmaker, sd, produto-final, prancha, contrato]
    related_skills: [maker-blueprint, prancha-maker, vault-labmaker, labmaker-ops]
---

# Tipo de artefato da SD — o contrato que decide o desenho

## When to Use

- Vou gerar, revisar ou auditar uma SD do LabMaker e preciso saber **o que o aluno constrói**.
- A prancha saiu genérica, com "caixa de MDF" sem função, ou escolheu o desenho errado.
- Vou mexer no prompt de geração, no `definicao.py` ou em qualquer coisa que leia `produto_final`.
- Uma SD antiga (sem o campo) precisa ser classificada.

## Por que o campo existe

O professor de Biologia entende de Biologia — não de MDF, Arduino, sensor ou LED.
A razão de ser do sistema é **integrar o pedagógico ao maker**; se a SD não se
compromete com o que será construído, o laboratório volta a ser espaço subutilizado
e o desenho vira adivinhação. O campo é o ponto onde a SD assume o compromisso.

Por isso ele é **fechado na geração**, não interpretado na hora de desenhar:
interpretação em tempo de desenho erra em ~25% dos casos e o erro é invisível
(o desenho sai plausível).

## Os três tipos e o que cada um obriga

| valor | definição | materiais coerentes | página 2 |
|---|---|---|---|
| `recipiente` | corpo com volume interno que recebe, contém ou separa material | tubo/cano PVC, garrafa, caixa d'água, proveta | corte com níveis e ΔV |
| `eletronico` | sente e reage: sensor e/ou controlador, devolve leitura ou acionamento | Arduino/ESP, sensor, protoboard, jumpers, atuador | esquema de ligação (Fritzing) |
| `estrutura` | arranjo físico que apoia, sustenta, transporta ou demonstra movimento | MDF, madeira, papelão, fixação | vista montada |

**Requisitos que não se negociam** — sem eles o tipo está mal declarado:

- `recipiente` → fundo vedado (tampa, cap ou cola), nível inicial/final, amostra
  na posição real. Tubo em pé sem fundo é impossível, por definição.
- `eletronico` → sensor **com grandeza em unidade** (`°C`, `lux`, `cm`, `%UR`),
  ligação pino a pino, e quem mede encostado no que é medido.
- `estrutura` → apoio declarado para **cada** peça; MDF 3 mm não sustenta peso sem
  reforço.

Nenhum tipo admite peça flutuante, peça sem razão física para estar onde está, ou
medição sem unidade. O detalhe do desenho fica na skill `maker-blueprint`.

## Regras do prompt (regra 13 do `plano_system`, versão v9)

1. Valor único — proibido "ou", "e/ou", "híbrido", duas respostas.
2. Coerência com `materiais`: `eletronico` exige sensor/controlador na lista;
   `recipiente` exige o corpo com volume; `estrutura` exige estrutura + fixação.
3. Quando o tema admite duas entregas, vale a versão **física**, a que o aluno
   constrói com as mãos. Digital é sempre apoio (relatório, simulação, slide).
4. Produto intangível (só relatório, só app, só apresentação) **obriga** declarar
   o artefato físico que o acompanha. O LabMaker entrega objeto construído:
   SD sem corpo físico não é entregável.

`formato` acompanha a mesma regra: **uma** forma de entrega, não "maquete ou
simulação digital". Ambiguidade no `formato` é o mesmo defeito em outro campo.

## Hierarquia de leitura no código

1. `produto_final.tipo_artefato` (campo) — `definicao.tipo_declarado()`
2. texto de `produto_final.descricao` + `formato` — `definicao.tipo_pelo_produto_final()`
3. eletrônica nos materiais → `eletronico`
4. tubo/cano/PVC → `recipiente`
5. resto → `estrutura`

Quando o modelo omite o campo, `_garantir_tipo_artefato()` (`app/main.py`) deriva
pelo texto e grava `tipo_artefato_origem = "derivado"`. **Nunca sobrescreve valor
inválido** — isso é trabalho do retry, senão o erro fica mascarado.

Valor fora do enum ou ambíguo entra no retry único; se persistir, vira
`_aviso` **BLOQUEANTE** na SD. Ausência do campo não é erro (é derivável).

## O professor não vê o campo

`tipo_artefato` é metadado de desenho: fica no JSON, decide a prancha e **não**
aparece na SD impressa. Na seção "Produto Final" o professor lê só `descricao`,
`formato` e `socializacao` (decisão do Armando, 03/12/2026). Não expor sem pedido.

## Auditar o contrato em SDs reais

A imagem `armando-api` copia só `app/` e `llm.py` (cwd `/app`, sem `tests/`, sem
`pytest`), e `docker run` direto não lê o `.env` de produção. Rodar via compose e
montar o script:

```bash
cd /home/armando/backend
docker compose -f infra/docker-compose.yml --env-file .env run --rm --no-deps \
  -e PYTHONPATH=/app -v /home/armando/backend/tests/auditar_v9.py:/tmp/auditar_v9.py \
  api python /tmp/auditar_v9.py
```

O script **tem de stubbar a persistência** para não gravar SD de teste no banco de
produção: `import app.main as m; m._salvar_plano = lambda *a, **k: 0`.

Conferir em cada SD gerada, além do tipo presente:

- `_validar_tipo_artefato(plano)` vazio (sem ambiguidade, sem valor fora do enum);
- `_aviso` sem `BLOQUEANTE`;
- **coerência com a lista de materiais** — é o teste que pega tipo trocado:
  `eletronico` sem Arduino/sensor na lista está errado, mesmo com o campo válido.

Testes de unidade: `tests/test_tipo_artefato.py` (enum, caixa alta, campo vencendo
texto livre, SD antiga, ambiguidade, não sobrescrever inválido).

## Pitfalls

- **A mesma temática pode sair com tipos diferentes em gerações diferentes.** Não é
  falha do contrato: a âncora sorteada muda e a SD inteira muda. O campo garante
  coerência interna, não repetibilidade. Auditar coerência, não igualdade.
- **`formato` diz a forma, não o tipo.** "Protótipo funcional" serve aos três tipos
  e domina as SDs antigas — por isso ler só o texto acerta ~75% e erra o resto.
- **Heurística de reserva acerta o tipo e perde o porquê.** Quando a chamada ao
  modelo falha, a classificação por palavra-chave produz desenho estruturalmente
  correto e didaticamente vazio. Tratar como provisório e avisar, não apresentar
  como definitivo.
- **Tipo ambíguo não gera prancha.** Se a SD diz "recipiente ou estrutura", o
  desenho escolhe um dos dois e parece correto — bloquear antes de desenhar.
- **Acento quebra o enum.** O token é `eletronico` (sem acento); `eletrônico` cai
  fora e, sem normalização, a SD perde o campo.
- **Mexer no prompt de SD afeta toda SD nova.** Mudança de contrato exige lote de
  geração real antes de publicar, não só teste de unidade.

## Rollback

Reversão do contrato = voltar o `_PROMPT_VERSION_PLANO` e o `plano_system.txt`
para a versão anterior; o código tolera SD sem o campo (hierarquia 2–5), então
não é preciso migrar dado nem tocar nas SDs já geradas.
