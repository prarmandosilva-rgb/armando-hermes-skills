# Design de módulos e refatoração segura

Base: *A Philosophy of Software Design* (John Ousterhout) — complexidade é o
inimigo, módulos profundos escondem decisões — e *Refactoring* (Martin Fowler) —
mudança de estrutura em passos pequenos, cada um verde, sem alterar contrato.

## 1. Complexidade é o inimigo

- **Definição operacional**: complexidade é tudo que dificulta entender e
  modificar o sistema. Não é tamanho de arquivo; é _quanto custa descobrir o que
  uma mudança vai quebrar antes de fazê-la_.
- **Sintomas** (Ousterhout): dependências emaranhadas, obscuridade (decisão
  importante não visível), propagação de mudança (uma edição toca N lugares),
  acoplamento a mudança alta e carga cognitiva perpétua.
- **Regra**: se a refatoração aumenta o número de arquivos sem reduzir o número
  de contratos que você precisa conhecer, ela _aumentou_ a complexidade.
- **Sintoma prático**: quando o diff de um corte exige entender outras 6 partes
  do sistema para saber se está certo, pare — a fronteira está errada.

## 2. Módulos profundos vs rasos

- **Profundo**: interface estreita, implementação espessa. Quem usa precisa
  saber pouco; o módulo esconde decisões (formato, retry, cache, ordem).
- **Raso**: interface quase tão complexa quanto a implementação — cria
  indireção sem esconder nada. Piora o código: a pessoa agora abre dois lugares
  para ver a mesma linha.
- **Exemplo**: `rotas.py` com 40 endpoints finos que só fazem 2 linhas cada é
  raso; `db.py` com `get_or_create_user(token) -> User` que esconde
  normalização, upsert e cache é profundo.
- **Critério**: o módulo vale a pena se existir porque **esconde uma decisão ou
  um invariante**, não porque o arquivo estava longo.
- **Interface = contrato**: nome, parâmetros, retorno, exceções e efeitos
  colaterais. É isso que precisa sobreviver ao fatiamento.

## 3. Informação oculta

- **Princípio**: cada módulo deve esconder uma decisão de design; se dois
  módulos decidem a mesma coisa, há acoplamento escondido e um deles vai ficar
  desatualizado (Ousterhout: "information leakage").
- **Design it twice**: antes de cortar, esboce **duas** divisões em 10 minutos,
  de preferência por eixos diferentes (por camada vs por domínio). Compare qual
  esconde mais e qual mantém menos contratos abertos. Escolha uma; não escreva as
  duas.

## 4. Critérios seguros para fatiar um arquivo grande

- **Corte por coesão**, não por tamanho. Bom sinal: um grupo de funções que
  compartilha o mesmo estado, o mesmo formato ou a mesma razão de mudar (mesma
  "reason to change").
- **Formas seguras de corte**, em ordem de preferência:
  1. funções puras / utilitárias sem estado (`parsing`, `formatação`, `cálculo`)
     — o corte é mecânico e testável isolado;
  2. camada de I/O atrás de funções já nomeadas (repositório, cliente HTTP) —
     ela consegue um fake e o resto fica testável;
  3. constantes, defaults e tabelas de configuração;
  4. subfluxos de orquestração por etapa (`carregar → validar → processar →
     gravar`), cortados na fronteira onde já existe um comentário de seção.
- **Ordem segura**, sempre a mesma:
  1. salvar o "oráculo": rode o que existe e anote o resultado (skip/xfail
     incluídos); liste as rotas/símbolos públicos em teste de import;
  2. extrair só o corpo para o novo módulo, sem renomear nem mudar assinatura;
  3. importar no arquivo original e delegar (`from novo import f`, manter a
     chamada de onde estava);
  4. rodar o alvo em verde e o teste de rotas;
  5. só então remover do original, e só depois renomear/limpar.
- **Preservar contrato de fachada**: names usados fora, imports relativos,
  query strings, nomes de parâmetros (ex.: `request.params`), código de status,
  ordem de registro de rotas e efeitos colaterais de import (registro, decorators,
  `startup`). Cuidado especial com ordem: mover uma função após um bloco de
  registro muda a ordem de rotas sem mudar um caractere.
- **Re-exportar temporariamente**: se o arquivo grande é importado por outros
  módulos, um `from novo import x` no original mantém o contrato até a limpeza.
- **O que NÃO fatiar**: função/ bloco com estado global mutável e efeito lateral
  em import; closure que captura variável do envelope; arquivo sem cobertura e
  sem consciência de quais são os pontos de entrada; `main()` que é o ponto de
  boot da aplicação; o último dia antes de deploy; código que você ainda não
  entendeu ou cuja razão de existir não dá para explicar em uma frase.
- **Proibição de arrasto**: nada de renomear, reformatar ou "melhorar" durante
  o corte. Vai em commit separado depois — se sobrar.

## 5. Refatoração como método (Fowler)

- **Rede de testes é pré-requisito**, não consequência. Sem teste do comportamento
  atual (incluindo o bug atual), refatorar é adivinhar. Se não há cobertura e não
  dá para escrever sem montar o mundo (DB, browser), corte primeiro (a parte
  pura), depois teste.
- **Passos pequenos e verdes**: cada passo é atômico e reversível; rode o teste
  depois de cada um. Se ficar vermelho, desfaça o passo e tente outro — não
  "corrija" quebrando o contrato.
- **Commits separados**, um por passo lógico: corte mecânico / comportamento /
  limpeza. Nunca "refactor + feature" juntos: quando o teste quebrar, você
  precisa saber qual dos dois culpou.
- **Duas categorias que não se misturam** (Fowler): alterar comportamento (o
  que o sistema faz) vs refatorar (como ele faz). Preserve a observável — API,
  efeito externo, log de erro — ou é feature.
- **Preservar a assinatura** é a pequena-refatoração maiúscula: renomear
  parâmetro em módulo é quebra de contrato mesmo sem mudança de corpo.

## 6. Como provar que o contrato não quebrou

- **Teste de fachada**: um teste que importa os names públicos do módulo antigo
  (e, se houver, testa as rotas registradas) — falha se um símbolo sumir.
- **Teste de comportamento**: antes e depois, entradas reais → mesma saída,
  mesmos erros, mesmos códigos de status. Em rotas, snapshots de resposta e de
  conjunto de URLs (método + path + nome do endpoint) são baratos e peguam o
  caso `ordem/registro`.
- **Teste de efeito colateral**: se o módulo registra algo no import (decorator,
  handler, signal), verifique a contagem/ordem disso, não só a função.
- **Execução real quando possível**: um smoke que sobe o app e pede uma rota
  que passa por o caminho cortado (no mínimo `GET /` e uma rota autenticada).
- **Diff como evidência**: mostre o diff antes do corte (só movimentação: nada
  de renomear), e um diff de teste que compare antes/depois.
- **Não quebrou = três coisas**: (a) imports e nomes públicos idênticos (b)
  rotas e contratos idênticos (c) mesmos erros/status nos casos de borda.

## 7. Checklist de corte seguro

1. Li o arquivo inteiro e sei apontar a razão de existir de cada bloco?
2. O corte é por coesão (uma decisão/invariante escondido), não por linha?
3. Esbocei duas divisões e escolhi a que esconde mais?
4. Mapeei os pontos de entrada: imports, rotas, registro no import, `__all__`?
5. Existe teste que falha se um name público desaparecer?
6. Existe teste que compara antes/depois do comportamento (inclusive borda)?
7. O nome do novo módulo diz o que ele esconde (não é `helpers`)?
8. O corte mecânico é separado do commit de renomeação/limpeza?
9. Rodei o alvo + smoke de rotas em cada passo? (skip/xfail anotados antes)
10. Removi do original apenas o que já está delegado e verde?
11. O diff contém só movimentação? (renomear/reformatar = outro commit)
12. Consigo dizer, em uma frase, o que quebraria e por quê não quebrou?