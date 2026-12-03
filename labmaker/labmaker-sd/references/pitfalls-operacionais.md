# Pitfalls operacionais — gerar, auditar e publicar a SD

Cada item: regra + por que (mecanismo). O que mais custa tempo primeiro.

## Build, versão e publicação

- **Reconstruir a imagem antes de julgar o prompt.** `docker compose run` sobe a
  imagem já construída: editar `plano_system.txt`/`exemplo_sd.json` e rodar a
  geração sem `docker compose build api` faz o teste rodar contra o prompt velho e
  concluir (errado) que "o exemplo não funcionou". Antes de medir efeito:
  `docker compose ... build api` e, quando a dúvida for sobre conteúdo do prompt,
  imprimir `len(m._system_prompt())` e um `in` do bloco novo.
- **Commit no worktree não é código no deploy checkout — e o build roda no deploy.**
  `git worktree` cria um diretório separado (ex.: `feat-harness-sd`), e o build
  sobe a partir de `/home/armando/backend`, cujo ramo é `deploy-v8.1`. Dar push do
  worktree acerta o remoto e deixa o checkout local atrás: o `up -d --build` sobe
  a versão ANTERIOR com todo o painel dizendo "publicado". Depois do push, no
  checkout de deploy: `git fetch origin && git merge --ff-only origin/deploy-v8.1`
  e conferir `git log --oneline -1` = o mesmo hash empurrado; só então build. E
  provar no container, não no log do build:
  `docker exec labmaker_api python -c "import app.main as m; print(m._PROMPT_VERSION_PLANO)"`.
  Sintoma que denunciou: health `ready`, push `0 0`, e a versão impressa era a
  anterior.
- **`build` não publica.** O container só assume o código novo com `up -d api`.
  Antes de auditar, confirmar qual prompt está em execução:
  `docker exec labmaker_api python -c "import app.main as m; print(m._PROMPT_VERSION_PLANO)"`.
- **Subir a versão do prompt quebra o teste de versão.** Existe um teste que
  afirma a versão corrente (`test_versao_prompt_vNN`) em `tests/test_tema_sem_tema.py`;
  ao bumpar `_PROMPT_VERSION_PLANO`, atualizar o teste no mesmo commit.
- **Push vai para DOIS ramos, e nunca com `force`.** O remoto tem `main` e
  `deploy-v8.1`, e a VPS rastreia o segundo; empurrar só um deixa o outro semanas
  atrás e cria divergência silenciosa (o `main` chegou a ficar parado enquanto a
  árvore local avançava). Antes de qualquer push: `git status -sb` — é a linha que
  diz em qual ramo você está e quantos commits está à frente/atrás —, depois
  `git fetch`, e push nos dois com a chave explícita
  (`GIT_SSH_COMMAND='ssh -i ~/.ssh/labmaker_deploy -o IdentitiesOnly=yes'`, porque
  a `~/.ssh/config` fixa outra deploy key). Conferir com
  `git rev-list --left-right --count HEAD...origin/deploy-v8.1` = `0 0`.
  Roteiro completo em `docs/OPERACAO.md` do repo; se o push não passar como
  fast-forward, parar e reportar ao Armando — "resolver" com force apaga trabalho.
- **Tela autenticada não se confere no preview local.** Subir a imagem do
  frontend numa porta local devolve 200, mas o que aparece é "Verificando
  acesso…": o gate é o Cloudflare Access, que só existe em produção. Print do
  preview local não prova nada sobre o formulário — o gate real é
  `npx tsc --noEmit` + `docker compose build frontend`, e a conferência visual
  (desktop e celular) só vale depois do deploy aprovado. Dizer isso ao Armando ao
  entregar, em vez de prometer screenshot que não tem.

## Schema, validação e testes

- **SD longa é truncada sem `max_tokens` — e há mais de um caminho de chamada.**
  Com metodologia detalhada e rubrica 4×4, a resposta passa do limite padrão do
  provedor e o JSON chega cortado; o erro que o operador vê é "LLM não retornou
  JSON válido", que esconde a causa. Corrigir o teto em `gerar()` **não** conserta
  `gerar_json()`: são wrappers separados, e o segundo ficou sem `max_tokens` e
  devolvia `None`. Ao mexer em teto/payload, `grep -rn "gerar_json\|def gerar"
  app/ llm.py` e passar o teto em TODOS os caminhos; ao acrescentar campos ao
  schema, revisar o teto antes de acusar o modelo.
- **Modelo de raciocínio gasta o teto inteiro pensando e devolve `content` null.**
  Medido: `finish_reason=length`, `completion_tokens=8000`, `reasoning_tokens=8000`
  — zero sobra para o JSON. O wrapper que lê `choices[0].message.content` sem
  checar recebe `None`, e o chamador quebra com `'NoneType' object has no attribute
  'strip'`, sem pista da causa real. Regra: o wrapper levanta `RuntimeError`
  citando `finish_reason`, `completion_tokens` e `reasoning_tokens`; e modelo de
  raciocínio exige teto muito maior (24.000 resolveu onde 8.000 zerava). Não trocar
  de modelo para "melhorar qualidade" antes de conferir o teto — o sintoma é
  idêntico ao de prompt ruim.
- **Resposta vazia: imprimir o que voltou, não o que se esperava.** Antes de mexer
  no prompt, instrumentar o caminho real — `spy` em `gerar` imprimindo
  `len(prompt)` e `type(retorno)` — e, se preciso, um `requests.post` cru para ler
  `finish_reason` e `usage`. Prompt de 60k caracteres também é achado: catálogo de
  habilidades + exemplos somados podem estourar o contexto sem nenhum erro claro.
- **Regra nova quebra os testes do comportamento proibido.** Bloquear a redução de
  aulas quebrou dois testes que exercitavam o ciclo `4→2→6→4` — a suíte fica
  vermelha por um motivo que não é regressão, e o sinal se perde no meio das falhas
  conhecidas. Procurar quem testa o comportamento proibido ANTES de acrescentar a
  regra e ajustar no mesmo commit, documentando o novo contrato no docstring.
- **Remover uma regra também exige reescrever seus testes.** Eles não se apagam:
  viram testes da regra que ficou (aqui: mínimo de 4 aulas, teto e bloqueio de
  redução). Quando o arquivo inteiro testava o caminho morto, reescrever o arquivo
  com docstring dizendo qual contrato vale agora — deixar testes órfãos ou
  apagados sem substituto tira a única prova de que a regra nova existe.
- **Apertar um campo do schema de request derruba fixtures alheias.** `n_aulas`
  de `int=6` para opcional `ge=4` fez ~20 testes falharem só porque montavam a
  request com `n_aulas=3` arbitrário — e um deles (rate limit) passava o número
  dentro de um `PAYLOAD` global, longe do teste. Antes da suíte:
  `grep -rn '"n_aulas": [0-9]\|n_aulas=[0-9]' tests/` e distinguir os modelos
  homônimos (agendamento tem `n_aulas` próprio, `ge=1`, e não muda).
- **Validador novo precisa de prova de NÃO-falso-positivo.** Gerar SD real duas
  vezes (com teto e sem teto) e confirmar `_aviso` vazio: validador que rejeita SD
  boa queima as duas chamadas de LLM — pior que não ter validador. Teste unitário
  prova que rejeita o errado; só a geração real prova que aceita o certo.
- **Aviso bloqueante do professor: abrir a SD antes de repassar.** Validador que
  procura vocabulário fixo erra por sinônimo, e o aviso chega ao professor como
  "não use em sala". Casos: "Adesivo plástico para PVC" não casava com
  cola/fita/parafuso; "Chumbada Pesca Oliva 1 kg" não casava com carga. Nos dois,
  a SD estava certa. Procedimento: ler o `_aviso`, abrir o `plano_json` e conferir
  item por item se a lista realmente não tem o material; separar quantos problemas
  são do modelo e quantos são do validador, e dizer isso ao Armando separadamente.
  Corrigir o vocabulário (`_UNIAO`, `_CARGA`) e travar cada sinônimo com teste de
  falso positivo. Regra: **lista de gatilho é dada de domínio, não constante do
  código** — toda SD real que acusar item presente na lista vira uma entrada nova.
- **JSON quebrado do modelo pequeno não pode derrubar a geração.** Fórmula com
  barra invertida (`\Delta`, `\cdot`) e vírgula sobrando antes de `}`/`]`
  aparecem justo quando a SD fica mais concreta (Química, Física). `_extrai_json`
  repara as duas (escapar `\` que não inicia escape válido; remover `,` antes de
  fechamento) e, se ainda falhar, a falha de parse consome a 1ª tentativa e
  pede "responda SÓ o objeto JSON" na 2ª, em vez de 502 imediato.
- **Um retry só.** Duas chamadas de LLM por SD; se a validação persistir, a SD sai
  com `_aviso` BLOQUEANTE. Não empilhar validações pesadas na mesma etapa: o
  modelo só corrige o que cabe na mensagem de correção.
- **Mensagem de aviso só vale para a regra que existe hoje.** Ao remover uma
  validação, varrer a skill atrás das frases que a descrevem: um pitfall que ensina
  a "ler o aviso bloqueante de duração" vira desinformação no dia em que a checagem
  sai.
- **Pytest de worktree com `.env` montado read-only precisa do arquivo-alvo.**
  Montar `-v ~/.labmaker-test.env:/src/.env:ro` sobre um worktree montado `:ro`
  falha ("make mountpoint /src/.env: read-only file system") porque o worktree
  não tem `.env`. `touch .env` no worktree antes e `rm -f .env` depois.
- **Trocar um bloco de teste por substituição de trecho falha em silêncio.** Um
  `replace` cujo trecho não existe aborta antes de gravar ou deixa o arquivo meio
  editado; a suíte segue rodando o teste antigo e a falha parece regressão de
  código quando é edição que não entrou. Fatie por índice
  (`s.index("def test_x")`) e reescreva a cauda, imprima o marcador encontrado
  ANTES de escrever, e rode só aquele arquivo antes da suíte inteira.

## Conteúdo gerado e render

- **Campo novo precisa de destino claro: dado ou documento.** Campo de validação
  (fase, momento, papéis, material por aula) não vai para o detalhamento — vai para
  o validador e para a seção que o professor consulta (Avaliação). Só o que ele lê
  naquela aula (título, pontos) aparece no documento. Acrescentar os dois lugares
  "para não ficar invisível" incha o texto sem informar.
- **Passos saem com número duplicado.** O modelo numera o próprio passo
  ("1. Exibir…") e o renderer numera de novo. Remover no render com
  `re.sub(r"^\s*\d+[.)]\s*", "", texto)` e travar com teste — pedir no prompt não
  segura, o comportamento volta.
- **Habilidade de Computação não fica em `componentes[].habilidades`.** Fica em
  `bncc_computacao`. Auditar só o primeiro campo conclui que faltam competências
  que já estão na SD — não afirmar ausência sem varrer o `plano_json` inteiro.

## Código do portal

- **Inserir condicional no meio de concatenação implícita de strings quebra o
  arquivo.** `user_prompt = (f"..." + (x if y else z) f"...")` é
  `SyntaxError: invalid syntax`: dentro dos parênteses, literais adjacentes
  continuam sendo concatenação implícita. Calcular a variável antes do bloco
  (`teto_txt = ...`) e concatenar com `+ teto_txt +` explícito.
- **Remover um bloco de UI derruba o `tsc` em cascata.** Apagar o componente do
  render não basta: imports, tipos, constantes e helpers que só ele usava viram
  `TS6133` um por um. Remover o componente e rodar `npx tsc --noEmit` em
  `frontend/` até zerar. `npm run build` na VPS pode falhar por dependência nativa
  do rollup e não é o caminho de deploy — o gate é `docker compose build frontend`.
