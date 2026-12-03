# Onde cada componente curricular se encaixa (SC / Ensino Médio)

Fonte primária: **Caderno 4 — Portfólio dos CCEs** (SED/SC, 2021, 360 p.),
`https://www.sed.sc.gov.br/wp-content/uploads/2024/04/Caderno-4-.-Curriculo-Base-do-Ensino-Medio-de-Santa-Catarina.pdf`,
mais a página do Novo Ensino Médio da SED. Use esta tabela para decidir a área de um componente
**antes** de acrescentá-lo à lista do portal.

## A estrutura

- **Formação Geral Básica** = BNCC, nas 4 áreas: Linguagens (LGG), Matemática (MAT),
  Ciências da Natureza (CNT), Ciências Humanas (CHS).
- **Parte Flexível** = itinerários: Projeto de Vida, 2ª Língua Estrangeira, **Componentes
  Curriculares Eletivos (CCEs)** e Trilhas de Aprofundamento.
- O portfólio dos CCEs agrupa os componentes em **6 grupos**: as 4 áreas + duas *áreas de
  concentração* — **Ciência e Tecnologia** e **Componentes Integradores**. A segunda existe para
  "os componentes que integravam mais de uma área, temas contemporâneos transversais e outros".

## Grupos e componentes (amostra do portfólio)

| grupo | componentes |
|---|---|
| Ciências Humanas (CHS) | Estudos e Práticas em Ciências Humanas; Diálogos Contemporâneos das Juventudes; Pesquisa de Campo e Intervenção Local; **Estudos e Projetos Culturais** |
| Ciências da Natureza (CNT) | Conhecimento Científico em Ciências da Natureza; Experimentação e Outras Práticas Investigativas; Sociedade, Saúde e Meio Ambiente |
| Ciência e Tecnologia | Educação Tecnológica; Cultura Digital; Pensamento Computacional |
| Componentes Integradores | Estudos Dirigidos; Educação Empreendedora; Projeto de Intervenção; **Projeto de Pesquisa e Iniciação Científica (PPIC)** |
| Linguagens (LGG) | Práticas Corporais; Práticas das Linguagens Artísticas; Práticas em Libras; Práticas de Linguagem no Campo Jornalístico-Midiático; Práticas de Linguagens e Intervenção Sociocultural; Letramento Literário com ênfase na literatura local |

## Classificação adotada no LabMaker

| nome na lista do portal | área(s) no catálogo | por quê |
|---|---|---|
| PPIC — Projeto de Pesquisa e Iniciação Científica | `CNT + CHS + LGG` (integrador) | o próprio documento diz que os projetos "podem ser desenvolvidos ... em quaisquer áreas do conhecimento" |
| Estudos e Projetos Culturais ("Projeto Cultural") | `CHS` | é o 4º CCE da área de Humanas; é o nome que aparece na ficha da escola |
| Metodologia Científica | `TP` | não é CCE do portfólio: é componente da formação técnica (EMIEP), aparece na matriz do curso técnico |

## Regra para componente novo

1. Procure o nome no Caderno 4 (extraia o PDF e use `grep`/`find` no texto; são 360 páginas).
2. Se estiver num dos 4 grupos de área → essa área.
3. Se estiver em **Componentes Integradores** ou o texto disser que atravessa áreas → tratá-lo como
   integrador (lista de áreas + seleção por afinidade no `load_rag_context`), não escolha uma área
   "mais parecida".
4. Se não estiver no portfólio, veja em que matriz ele é dado (curso técnico → `TP`).
5. Prove no container em execução: `m._areas_do_componente('<nome>')`.

## Por que isso importa

`habilidades` é indexada por área. Área errada = SD com habilidades de outra disciplina (um PPIC
sobre cultura saindo com EM13CNT de Física), ou nenhuma habilidade quando a área é `None`. É falha
silenciosa: o documento abre normal e o erro só aparece pedagogicamente.
