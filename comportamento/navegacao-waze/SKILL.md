---
name: navegacao-waze
description: "Use ao dar rota. Entregar link do Waze, não Google Maps."
version: 1.0.0
metadata:
  hermes:
    tags: [waze, navegacao, rota, maps, localizacao, precisao]
    category: comportamento
    requires_toolsets: [terminal]
---

# Navegação com Waze (preferência do Armando)

Armando navega com **Waze**, e pede que o bot entregue o link do Waze — não
Google Maps. Vale para qualquer turno que termine em "vá até X" / "qual a rota".

## Regra

Ao mostrar um destino ou uma rota, gere o **link do Waze**:

```
https://waze.com/ul?ll=LAT,LON&navigate=yes
```

- `ll=LAT,LON` — só o destino, sem origem: o Waze usa a posição atual do
  celular como partida. **Não** passe origem; o pino/origem do Hermes é
  aproximado e pioraria a rota.
- `&q=<nome do lugar>` (URL-encoded) é **opcional mas recomendado**: com o
  nome, o Waze resolve o destino na própria base de lugares dele (entrada do
  prédio) em vez de só o ponto de coordenada. Use quando souber o nome.
- Os links do `maps_client.py` (skill `maps`, hub, de terceiros) apontam para
  Google Maps. **Não editar aquela skill** — componha o link do Waze na
  resposta a partir das coordenadas que ela devolve (`maps_url`,
  `directions_url`, lat/lon dos POIs).

## Precisão: por que o destino "fica uns metros à frente"

É esperado, em três camadas — só a primeira está sob nosso controle:

1. **Fonte da coordenada (OSM).** Um POI do OpenStreetMap é um ponto colocado
   por quem mapeou; costuma ficar no centro do lote/prédio, não na porta.
   Prefira sempre **node** (ponto, já é a posição do POI) em vez de
   `way` + `out center` (centro da caixa delimitadora, erra dezenas de metros
   em lotes grandes). Use `addr:housenumber`/`addr:street` quando existirem.
2. **Desenho do Waze.** O Waze encerra a rota na **via mais próxima**, não na
   porta. Lugar recuado do asfalto (pátio, estacionamento) sempre para alguns
   metros antes/depois da entrada — comportamento normal, não erro nosso.
3. **GPS do celular.** ±5–15 m em área urbana.

Como melhorar: (a) mandar `q=<nome>` para o Waze usar a base dele; (b) usar
nó de POI, não centro de way; (c) quando o lugar tiver `entrance`/endereço no
OSM, dar o endereço. O resto (2 e 3) não está sob nosso controle.

## Ampliar a busca quando o resultado vier fraco

O `maps_client.py --radius` é **500 m por padrão** — estreito demais fora do
centro. Escale sem o Armando pedir quando a lista voltar vazia ou curta:
1. Raio: 500 m → 1 km → 3 km → 10 km.
2. Categorias: não existe "pizzaria"; combine `restaurant`, `fast_food`,
   `cafe`, `bakery`.
3. Termo livre: Overpass direto com `around:NNNN` + `["name"~"pizza",i]` /
   `["cuisine"~"pizza",i]`, `out center tags`, endpoint
   `https://overpass-api.de/api/interpreter`. O termo livre costuma multiplicar
   o resultado por várias vezes quando a categoria não existe na lista fixa.

Roteamento por distância de carro: OSRM
`https://router.project-osrm.org/route/v1/driving/LON,LAT;LON,LAT?overview=false`
(note a ordem **lon,lat**). Distância em linha reta ≠ de carro; informar as duas.

## Pino (localização por Telegram)

Armando prefere o **pino manual** ao GPS automático (privacidade: ele escolhe
o ponto e o momento). No Telegram: clipe 📎 → Localização → "Enviar minha
localização atual" ou "Escolher no mapa". O pino chega ao agente como texto com
as coordenadas (+ nome/endereço se for venue). Use a coordenada como origem.

Não pedir nem depender de GPS automático (`mobile_location`): o pino manual é
mais privado e suficiente, e a coordenada do pino é tão boa quanto a do GPS.
