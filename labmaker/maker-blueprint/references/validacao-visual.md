# Validação visual automática da prancha (Chromium + modelo de visão)

Portão entre "o SVG foi gerado" e "o professor vê a prancha". Roda a cada
prancha; reprova antes de exibir.

## Pipeline

1. `render_png(svg)` — Playwright síncrono, Chromium headless, `--no-sandbox`,
   viewport 1000×700 com `device_scale_factor=2` (texto pequeno não é lido em
   1×). Import do Playwright **dentro da função**: o pacote não está no container
   da API e o import no topo derruba a aplicação inteira.
2. `avaliar_imagens(pngs)` — POST em `https://openrouter.ai/api/v1/chat/completions`
   com as imagens em `data:image/png;base64,...`.
3. `validar(svgs)` — junta as duas páginas e devolve
   `{"aprovado": bool | None, "defeitos": [...]}`.

## Escolher o modelo de visão

Não fixar nome de memória: modelo é retirado do catálogo e a chamada passa a
devolver **HTTP 404**, que parece erro de rede e não é. Descobrir na hora:

```python
import json, urllib.request
d = json.load(urllib.request.urlopen("https://openrouter.ai/api/v1/models", timeout=60))
for m in d["data"]:
    arch = m.get("architecture") or {}
    if "image" in (arch.get("input_modalities") or []):
        print(m["pricing"].get("prompt"), m["id"])
```

Expor como `PRANCHA_VISAO_MODEL`. Modelos gratuitos com entrada de imagem
existem e bastam para este checklist (ex.: `deepseek/deepseek-v4.1-flash-1017`).
Antes de gastar, confirmar que o id aparece com `image` em `input_modalities`.

## Prompt

Papel de professor de desenho técnico; avaliar **pergunta por pergunta** (as dez
do aluno), não "a imagem está boa?". Saída obrigatória, sem prosa:

```json
{"aprovado": false,
 "defeitos": [{"pagina": 1, "problema": "...", "onde": "..."}]}
```

Itens que o modelo deve caçar: peça sem apoio, recipiente em pé sem fundo, peça
atravessando outra, rótulo sobreposto/ilegível, cota sem linha de extensão, balão
sem linha de chamada, artefato sem relação com o texto da SD.

**Dizer ao modelo qual página 2 esperar.** O prompt precisa declarar que a página
2 muda com o tipo do artefato (corte com níveis para recipiente; esquema de
ligação em vista superior para eletrônico). Sem isso ele reprova um esquema
Fritzing correto com "não é o corte de funcionamento solicitado" — falso
positivo que custa uma rodada inteira de ajustes no desenho errado.

## Falha aberta (não negociável)

Erro de rede, chave ausente ou Playwright indisponível devolvem
`{"aprovado": null, "erro": "..."}` e a geração **segue**, com aviso. Só
`aprovado is False` bloqueia (HTTP 422 com a lista de defeitos). Um validador que
cai junto com a internet vira indisponibilidade do produto.

## Como ler o veredito

- Defeito **cosmético repetido** (cota solta, balão colidindo) = bug do renderer;
  corrigir no código, não pedir nova geração ao modelo.
- Defeito de **conteúdo** ("artefato sem relação com o texto") = falta a definição
  do artefato. Nenhum ajuste de desenho resolve; voltar ao passo de definição.
- Reprovação em série da mesma página: parar depois de duas tentativas e devolver
  para a definição, em vez de insistir no desenho.
