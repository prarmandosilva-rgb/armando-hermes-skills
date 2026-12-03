---
name: labmaker-artefato
description: "Definir e auditar o artefato da SD (tipo, nome, peças)."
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

> O **percurso pedagógico** da SD (três momentos, ordem teoria → maker, rubrica,
> proporção de aulas) fica na skill `labmaker-sd`. Artefato bem definido dentro
> de SD com a ordem invertida continua reprovado — auditar as duas coisas.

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

## Identidade do artefato — o degrau que o tipo não cobre

`tipo_artefato` responde **com que desenho** o artefato se parece. Não responde
**qual objeto** o aluno constrói. Os dois são necessários, e o segundo é o que
falta quando a SD sai tecnicamente correta e didaticamente vazia.

- `descricao` tem de **nomear o objeto**: "guindaste de torre em treliça" passa;
  "maquete estrutural funcional que demonstra equilíbrio estático" reprova — é
  categoria, não objeto. Teste: um aluno lê a descrição e sabe o que vai montar?
- A lista de `materiais` é a **lista de peças desse objeto**. Se o objeto nomeado
  tem mastro em treliça e a lista é placa de MDF + parafusos, a SD está errada
  mesmo que o tipo (`estrutura`) esteja certo.
- **Quantidade entra na auditoria.** 76 porcas e 100 arruelas para uma maquete
  escolar é sinal de lista inflada para "parecer kit" — conferir se cada peça tem
  função construtiva.
- **Peça que o objeto exige e a lista não tem = defeito da SD**, não da prancha:
  devolver para a geração em vez de o desenho inventar substituto.

## Antes de acusar falta de estoque, consulte o inventário

A objeção "o laboratório não tem isso" precisa de prova. O inventário real está
em `lab.v_estoque` (schema `lab`, não `public`):

```bash
docker exec labmaker_db psql -U admin -d labmaker_db -t -A \
  -c "select distinct nome from lab.v_estoque where nome ilike any(array['%palito%','%cola%','%barbante%','%isopor%','%copo%']) order by 1;"
```

Existem, por exemplo: espeto de madeira para churrasco 250 mm, pistola e refil de
cola quente, barbante de algodão, copo de isopor 120 ml, chapa de isopor 20 mm,
régua, trena, balança, paquímetro. Uma SD genérica **não** é consequência do
estoque — quase sempre é falta de identidade no produto final.

Corolário: proposta vinda de IA de uso geral (sem restrição de estoque) parece
melhor porque inventa material inexistente. Antes de usar como referência de
qualidade, filtrar o que é construível com `lab.v_estoque`; o que sobra é o alvo
legítimo.

## Regras do prompt (`plano_system`, regras 13 + 14–17 + 15.1)

1. Valor único — proibido "ou", "e/ou", "híbrido", duas respostas.
2. Coerência com `materiais`: `eletronico` exige sensor/controlador na lista;
   `recipiente` exige o corpo com volume; `estrutura` exige estrutura + fixação.
3. Quando o tema admite duas entregas, vale a versão **física**, a que o aluno
   constrói com as mãos. Digital é sempre apoio (relatório, simulação, slide).
4. Produto intangível (só relatório, só app, só apresentação) **obriga** declarar
   o artefato físico que o acompanha. O LabMaker entrega objeto construído:
   SD sem corpo físico não é entregável.
5. **`produto_final.nome`** (regra 14) — 2 a 6 palavras, o **objeto** concreto
   ("Guindaste de torre em treliça"). Categoria sozinha é proibida: "maquete",
   "protótipo", "modelo", "estrutura", "experimento", "dispositivo". Vale
   "maquete **de relevo urbano**", não "maquete estrutural funcional". Teste:
   se o nome caberia em outra SD, está errado.
6. **`produto_final.descricao`** (regra 15) — objeto nomeado + o que ele faz +
   **o que o aluno mede e com qual instrumento** do laboratório. "Demonstra o
   equilíbrio estático" reprova: não diz o que construir nem o que medir.
7. **`materiais` é a lista de peças do artefato** (regra 16) — todo item tem
   função na construção; quantidade plausível; material fora do inventário vai
   em `providenciar`.
8. **`materiais` cobre toda função do artefato** (regra 17) — união, carga/
   contrapeso quando se mede força/massa/torque, e o instrumento prometido. Ver
   "Cobertura funcional" abaixo.
9. **`produto_final.partes`** (regra 15.1) — de 2 a 6 **partes nomeadas** do
   objeto, cada uma com 1 a 4 palavras: `["base", "mastro", "lança",
   "contrapeso"]`, `["membrana externa", "núcleo", "mitocôndria", "Golgi"]`.
   Proibido nome-categoria ("parte 1", "componentes", "estrutura", "os
   materiais").

## Partes nomeadas — o que faz a aula de montagem ter 5 ou 6 pontos

`nome` diz o objeto inteiro; `partes` diz em que ele se decompõe. É a ponte entre
o produto final e a metodologia: `_validar_partes` exige que **cada parte apareça
pelo nome** em algum passo de aula de construção (comparação sem acento, com
tolerância a plural/flexão). "Montar as organelas" no plural não conta — a
mitocôndria precisa do seu próprio passo.

Por que existe: sem a lista, a IA comprime cinco peças num passo genérico e a
aula de montagem sai com a mesma grade da expositiva (4 pontos). Com a lista, a
montagem naturalmente vira uma sequência peça-por-peça e a quantidade de pontos
sobe. É validador de **profundidade**, não só de contrato: a mensagem de retry
nomeia as partes que faltaram.

`partes` é também a fonte do número de pontos da aula de montagem: **um ponto por
parte montada naquela aula, mais 2** (preparar a bancada e conferir/registrar).
Artefato com poucas partes — ou partes todas montadas numa aula só — produz SD com
a mesma silhueta de pontos de outra SD, e é o conteúdo, não uma tabela no
servidor, que deve decidir isso. Ver `labmaker-sd`.

Cinco validadores determinísticos em `app/main.py`: `_validar_tipo_artefato`,
`_validar_nome_artefato`, `_validar_quantidades`,
`_validar_materiais_funcionais` e `_validar_partes`. Todos entram no retry único
e, se persistirem, viram `_aviso` BLOQUEANTE.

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
`formato` e `socializacao` (decisão do Armando). Não expor sem pedido.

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
produção (o do tipo/nome/peças é `tests/auditar_v10.py`, mesmo comando):
`import app.main as m; m._salvar_plano = lambda *a, **k: 0`.

Conferir em cada SD gerada, além do tipo presente:

- `_validar_tipo_artefato(plano)` vazio (sem ambiguidade, sem valor fora do enum);
- `_aviso` sem `BLOQUEANTE`;
- **coerência com a lista de materiais** — é o teste que pega tipo trocado:
  `eletronico` sem Arduino/sensor na lista está errado, mesmo com o campo válido;
- **o objeto está nomeado** e a lista de peças constrói esse objeto (ver
  "Identidade do artefato"); quantidade implausível conta como defeito;
- **a lista cobre todas as funções do artefato** (ver "Cobertura funcional").

### A SD tem DOIS lugares de habilidade

`componentes[].habilidades` traz as do componente (CNT, MAT, CHS…); a BNCC
Computação fica em **`bncc_computacao`** (lista com `eixo`, `codigo`,
`justificativa`), e é renderizada em seção própria. Auditar habilidade lendo só
o primeiro campo faz concluir que faltam as de Computação quando elas já estão
lá. Antes de dizer que falta uma competência, buscar o código no `plano_json`
inteiro, não num campo só.

Testes de unidade: `tests/test_tipo_artefato.py` (enum, caixa alta, campo vencendo
texto livre, SD antiga, ambiguidade, não sobrescrever inválido).

### Gerar uma SD real (persistida) por script

Antes de auditar, confirmar que o container está com a versão nova do prompt:
`docker exec labmaker_api python -c "import app.main as m; print(m._PROMPT_VERSION_PLANO)"` —
reconstruir a imagem sem `up -d api` deixa o código novo no disco e o antigo em
execução, e a auditoria "passa" contra o prompt velho.

Mesmo comando de `compose run`, sem o stub e com `professor_email` real — a SD
entra na lista "Minhas SDs" daquele professor e serve de comparação lado a lado.
`_gerar_plano_core_interno` devolve `(plano_id, plano)`: imprimir o id é o que
permite citar a SD depois. Sem `professor_email`, a SD entra no banco mas não
aparece para ninguém no portal (caso das rotas n8n).

## Cobertura funcional — a lista tem de fechar com o funcionamento

A regra "todo material pedido tem função" não é suficiente: ela aceita lista
enxuta e incompleta. O defeito espelho — lista que não permite o artefato
funcionar — só aparece quando se compara a **descrição do funcionamento** com as
peças.

Toda função que a descrição promete precisa de material na lista:

| função | material que tem de existir |
|---|---|
| montar a estrutura | peças estruturais (palito, espeto, MDF, tubo) |
| unir as peças | cola quente, cola PVA, fita, parafuso — sem união não há montagem |
| aplicar/medir esforço | carga e contrapeso (copo, porcas, areia, argila) quando o funcionamento mede força, massa ou torque |
| ler o resultado | instrumento (régua, trena, balança, paquímetro, multímetro, cronômetro) |
| observar o efeito | sensor/atuador/display no caso eletrônico |

Exemplo de reprovação: guindaste de treliça cujo funcionamento mede torque, com
lista de espeto + régua + balança e **sem cola e sem contrapeso** — descrição
promete o que a lista não permite executar. Auditar nessa ordem: descrever o
funcionamento em 3 passos, listar o que cada passo exige, conferir contra a lista.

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
- **Tipo certo não é artefato definido.** Campo `estrutura` + descrição
  "maquete estrutural funcional" passa em toda validação automática e não diz ao
  aluno o que construir. O validador do enum nunca vai pegar isso — só a leitura
  da descrição e da lista de peças pega.
- **Materiais genéricos são sintoma de artefato genérico.** A SD 997 pediu 76
  porcas e 100 arruelas para uma "maquete estrutural" — e o laboratório tinha
  espeto de churrasco, cola quente, barbante e copo de isopor, que é o que
  constrói treliça de verdade. Antes de culpar o estoque, comparar a lista
  pedida com o que existe: quantidade absurda indica que o modelo não sabia o
  que estava construindo.
- **Nomear o objeto não padroniza o objeto.** A mesma temática gera guindaste,
  ponte ou gangorra conforme a âncora sorteada. O ganho é a SD dizer *o que*
  construir e *o que* medir, não a repetibilidade.
- **Validador novo sem mensagem de retry não corrige nada.** O plano de retry
  monta o texto que o modelo lê; acrescentar um validador sem incluir os
  problemas dele nessa string faz o modelo repetir o mesmo erro e a SD sai
  bloqueante. Ao adicionar um validador, incluir a lista dele na mensagem de
  correção, no logger e no `_aviso`.
- **Buscar material por substring dá falso positivo.** "Régua **escolar**"
  contém "cola" e passou como material de união, deixando passar treliça sem
  cola. Comparar com limite de palavra (`\b`), nunca `in` em texto concatenado.
- **Lista de gatilho é vocabulário de domínio, não constante fechada.** O mesmo
  erro do substring aparece ao contrário: item que **está** na lista reprovado
  porque o validador não conhece o sinônimo — "Adesivo plástico para PVC" não
  casava com cola/fita/parafuso, "Chumbada Pesca Oliva 1 kg" não casava com
  carga. Toda SD real acusada assim vira uma entrada nova em `_UNIAO`/`_CARGA`,
  travada por teste de falso positivo. E "fita" sozinho não serve como união:
  "fita métrica" não cola nada — usar "fita adesiva"/"fita crepe".
- **Quantidade só é checável quando vem estruturada.** O validador de fixação
  lê `qtd` do item; se o modelo devolve o material como string, a checagem não
  roda (foi o caso das 100 porcas que passaram). Antes de endurecer a regra,
  lembrar que porca/arruela como **contrapeso** precisa ser muitas unidades: só
  é lista inflada quando a função do item é fixar.
- **Mexer no prompt de SD afeta toda SD nova.** Mudança de contrato exige lote de
  geração real antes de publicar, não só teste de unidade.

## Rollback

Reversão do contrato = voltar o `_PROMPT_VERSION_PLANO` e o `plano_system.txt`
para a versão anterior; o código tolera SD sem o campo (hierarquia 2–5), então
não é preciso migrar dado nem tocar nas SDs já geradas.
