# Modelo pedagógico da SD — referência de conteúdo

Modelo de sequência didática aprovado pelo Armando (pedagogo, orientador do
Maker). Serve de alvo de formato para a geração e de gabarito para auditoria.
Estilo: 4 fases, 45 min por aula, três momentos pedagógicos, ciclo maker
idear → construir → testar → otimizar.

## Tabela-resumo (raciocínio interno — NÃO vai para o documento)

Colunas: Fase | Aulas | Momento 3MP | Atividade central | Competência BNCC.

Esta tabela serve para a IA planejar e para o auditor conferir. O documento que o
professor recebe **não** imprime fases, momentos, atividade central nem tabela
alguma: só `### Aula N - título` e os pontos. Ver a seção "Formato do documento"
na SKILL.md.

| fase | aulas (exemplo 8) | momento | atividade central |
|---|---|---|---|
| Problematização | 1–2 | problematização | vídeo/caso real + pergunta norteadora + saberes prévios |
| Organização do conhecimento | 3–4 | organização | aula dialogada, lei e fórmulas, 2 problemas guiados |
| Construção e teste | 5–7 | aplicação | dimensionar → montar → testar carga crescente → registrar em planilha |
| Socialização | 8 | aplicação | protótipo + infográfico, perguntas entre equipes |

Proporção de referência: **metade do percurso em sala, metade no laboratório**.
A primeira aula no Maker não é a primeira aula da SD.

## Detalhamento por aula — o que cada uma precisa ter

Exemplo de aula de organização (conceito):

- derivação da relação a partir de uma lei conhecida;
- cálculo com os dados reais do projeto da equipe;
- exercício de previsão ("se a carga está a 30 cm, qual o momento?");
- entrega de uma ficha/planilha em branco para a etapa de construção.

Exemplo de aula de construção:

- escolha justificada de padrão/estratégia (reaproveitamento de solução);
- montagem em etapas (base, corpo, parte móvel);
- professor circula com pergunta-guia, não com a resposta;
- verificação visual intermediária antes de seguir.

Exemplo de aula de teste:

- série de medições com variação controlada;
- registro em tabela com coluna de resultado calculado;
- ajuste e repetição (otimização);
- registro fotográfico do teste final.

Exemplo de socialização:

- apresentação curta com defesa técnica baseada nos números;
- perguntas cruzadas entre equipes;
- autoavaliação com a rubrica.

## Trilha de aprendizagem (mapa do aluno)

Checklist por fase, com marcos verificáveis e selo a cada marco. Formato de
referência:

- **Compreender** — identificar a relação física; explicar o conceito com
  palavras próprias; resolver 2 problemas de equilíbrio/mecanismo.
- **Projetar** — escolher e justificar a estratégia; dimensionar (calcular as
  grandezas do equilíbrio); produzir o desenho técnico do protótipo.
- **Construir e testar** — montar sem deformação; realizar ≥3 testes com
  variação crescente; registrar em planilha; otimizar e repetir.
- **Comunicar** — infográfico com diagrama; apresentação oral de 3 min;
  responder perguntas com base nos cálculos.

## Rubrica de avaliação (4 dimensões × 4 níveis)

Dimensões: **Fundamentos**, **Protótipo**, **Registro**, **Comunicação**.
Níveis: 4 excelente / 3 satisfatório / 2 em desenvolvimento / 1 insuficiente.
Cada célula precisa de descritor **observável** (o que se vê no aluno), não de
adjetivo solto:

- Fundamentos: aplica as leis e justifica cada passo / aplica com um erro menor /
  usa as fórmulas com inconsistência conceitual / não aplica.
- Protótipo: equilíbrio com a maior carga da turma e estrutura rígida / atinge
  equilíbrio com pequena deformação / equilibra só com carga mínima / não atinge.
- Registro: dados completos, cálculos corretos, diagrama com legendas / dados
  completos com um erro / dados parciais ou sem diagrama / sem registro.
- Comunicação: argumenta e responde com base nos cálculos / apresenta bem,
  responde em parte / apresentação confusa / não apresenta.

## Costura com a trilha anual

O projeto é **pico de complexidade** de um bloco do ano, não evento solto: o
trimestre anterior entrega o pré-requisito (movimento → forças → equilíbrio).
A SD deve dizer em que ponto da espiral anual ela está; sem isso o aluno vê
saltos de assunto em vez de escada.

## Usar este modelo como fonte de few-shot

A profundidade das aulas descritas acima é a referência para escrever o exemplo
que entra no prompt. Ao converter para JSON exemplar:

- escolher um **tema distante** do que o professor costuma pedir, senão o modelo
  copia o conteúdo em vez da qualidade;
- detalhar por inteiro as aulas de **problematização e organização** — é a fase
  de conceito que sai rasa quando o exemplo só mostra maker;
- cada ponto do exemplo deve nomear o **trabalho intelectual** (derivar, calcular,
  prever, comparar), nunca o rótulo ("exposição dialogada", "discussão do tema").

## Critérios de qualidade para aceitar uma SD

1. Existe problema antes de existir solução?
2. A aula de conceito sistematiza (lei, fórmula, exercício) ou só "conversa"?
3. A quantidade de pontos acompanha o conteúdo de cada aula (não é grade igual em todas)?
4. A primeira atividade no laboratório vem depois do conceito?
5. Cada habilidade citada tem justificativa ligada ao projeto?
6. O artefato está nomeado e a lista de peças constrói esse artefato?
7. A rubrica descreve o que se observa, não o que se espera em abstrato?
