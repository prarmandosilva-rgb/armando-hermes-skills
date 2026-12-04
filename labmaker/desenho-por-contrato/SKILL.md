---
name: desenho-por-contrato
description: "Use when a drawing must come from a model-generated spec."
version: 1.0.0
author: Hermes Agent
license: MIT
tags: [desenho, contrato, isometrico, svg, prancha, llm, geometria]
metadata:
  hermes:
    tags: [desenho, contrato, isometrico, svg, prancha, llm, geometria]
    related_skills: [prancha-maker, maker-blueprint, roteamento-de-modelos]
---

# Desenho por contrato — a IA declara peças, o código resolve geometria

## When to Use

- Um desenho técnico (prancha, exploded view, montagem) tem de sair de um
documento gerado por modelo (SD, ficha, orçamento).
- O desenho atual "não corresponde" ao documento: sai um objeto genérico onde
deveria estar o artefato descrito.
- Vou estender um renderizador determinístico para aceitar peças de um contrato
em vez de adivinhá-las por palavra-chave.

## A regra que resolve o problema de raiz

**Geometria nunca vem do modelo.** Modelo de linguagem erra coordenada, ângulo e
sobreposição. Ele declara **o que é a peça e como ela se prende**; o código
deriva posição, empilhamento, ordem e escala.

O sintoma de não ter contrato: o renderizador classifica os materiais por regex
(MDF → placa, tubo → tubo) e produz geometria fisicamente válida com conteúdo
vazio — um guindaste de treliça sai como **uma placa**, um painel de matrizes sai
como quatro chapas de MDF. Nenhum validador de física reprova, porque a caixa é
válida; só a comparação com o documento expõe o erro.

## Forma do contrato

Uma entrada por peça, dentro do próprio documento que a descreve (no LabMaker,
`produto_final.pecas` da SD):

```json
{"nome": "barra da alavanca", "primitiva": "palito",
 "comprimento_cm": 45, "largura_cm": 3, "espessura_cm": 0.3,
 "material": "espeto", "quantidade": 1,
 "encaixe": {"em": "torre com fulcro", "tipo": "encaixa"}}
```

- **primitiva** limitada a um vocabulário que o renderizador sabe desenhar
(placa, bloco, cilindro, ficha, palito). Dimensão depende da primitiva: placa =
comprimento+largura+espessura; bloco = +altura; cilindro = diâmetro+altura;
ficha = diâmetro+espessura; palito = comprimento(+largura)+espessura.
- **encaixe** é relação, não posição: `base` (uma só, `em` vazio) · `apoia` ·
`encaixa` (atravessa: `z = alvo.z + max(alvo.h − h, 0)`) · `cola` · `parafuso`.
`em` aponta para o **nome exato** de outra peça.
- **quantidade** agrupa repetidas e o código distribui em grade sobre a peça de
apoio.

Regras de implementação que evitaram defeitos reais:

- Ordenar as peças por dependência do `encaixe.em` (topológico). Ciclo não pode
explodir: cai na ordem declarada.
- **Fallback obrigatório.** Sem o campo, ou quando o contrato não fecha na física,
usar o caminho antigo. Documento antigo tem de continuar imprimindo.
- **Validar sem bloquear o documento.** Primitiva desconhecida, encaixe órfão,
parte sem peça e ausência de base geram retry e log — não impedem a entrega.
Desenho ruim não invalida o documento pedagógico.
- O validador de física do renderizador continua mandando: peça sem apoio é
recusada, não desenhada torta.

## Renderizar peça repetida é uma peça

Instâncias do mesmo nome são **um grupo**: um balão, uma linha na lista com
`(×N)`, um degrau na vista explodida. Sem agrupar, 16 fichas viram 16 balões, 16
linhas idênticas na legenda e uma torre de 16 discos empilhados.

**Vaga de balão é busca finita, nunca `while`.** Incrementar o deslocamento e
voltar ao topo da faixa quando estoura prende o `render` para sempre — a
requisição morre por timeout, sem erro no log. Grade fixa e "vaga livre mais
próxima do alvo"; sem vaga, sobrepõe.

## Forma desenhada ≠ física da forma

Uma primitiva nova não pode herdar as regras de outra só porque desenha igual.
Peça sólida cilíndrica mapeada para a forma de **tubo de líquido** sofre a regra
"tubo em pé precisa de fundo": os contrapesos de uma balança foram
reposicionados para o chão e a cena saiu com 7 peças onde havia 10. Forma
própria, desenhada pelo mesmo código e isenta da regra de recipiente.

## Medir antes de opinar

Um script de linha de base transforma "ficou bom" em número. Métricas que
pegaram os defeitos: partes do documento cobertas pelas peças desenhadas, peças
por forma, materiais do documento que não entraram no desenho, peças flutuando,
cores de face distintas e balões.

E a prova visual: abrir o SVG no navegador com viewport largo (~1040 px) e olhar
a folha inteira — a legenda e o balão cortado só aparecem na imagem, nunca no
código.

## Pitfalls

- **Não peça SVG ao modelo.** Texto de SVG gerado por LLM não sobrevive a
sobreposição e escala; o contrato é o único ponto onde ele opina sobre forma.
- **Todas as faces com o mesmo tom = sem volume.** Três tons por face (topo mais
claro, uma lateral no tom, outra escura) e contorno mais grosso na borda da peça
que na aresta interna é o que faz o desenho ler como objeto.
- **Explodir por instância empilha em torre.** O deslocamento da vista explodida
é por grupo, não por índice de peça.
- **Contrato copiado do exemplo em vez do objeto.** Se o prompt mostra exemplos,
proibir citá-los: o modelo passa a comparar o protótipo com o exemplo e converge
todos os casos para o mesmo tamanho.
