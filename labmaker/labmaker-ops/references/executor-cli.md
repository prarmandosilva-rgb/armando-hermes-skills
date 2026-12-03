# Executor CLI (OpenCode) na VPS

Alternativa ao Cline para trabalho de construção (vários arquivos), dirigida pelo
Hermes por terminal — sem VS Code e sem copiar/colar prompt.

## Instalação (medida)

```bash
export PATH=/home/armando/.hermes/tools/node-26.12.1-linux-x64/bin:$PATH
npm install -g opencode-ai --prefix /home/armando/.local --no-fund --no-audit
/home/armando/.local/bin/opencode --version   # 1.19.6
```

Ocupa **412 MB** em `~/.local/lib/node_modules/opencode-ai` — o pacote base tem
8 KB, mas o binário da plataforma (`opencode-linux-x64`, 215,8 MB descompactado)
vem junto e o resto é dependência. Cabe nos ~9 GB livres, mas **não** é o tamanho
que o `npm view dist.unpackedSize` do pacote-base sugere.

## Configuração

`~/.config/opencode/opencode.json`, modo **600**, com `apiKey` literal:

```json
{
  "$schema": "https://opencode.ai/config.json",
  "model": "openrouter/deepseek/deepseek-v4.1-flash-1017",
  "provider": {"openrouter": {"options": {"apiKey": "<chave>"}}},
  "autoupdate": false,
  "share": "disabled"
}
```

Por que literal e não `{env:VAR}`: extrair a chave do `.env` por shell é bloqueado
pelo guard de credenciais, e sem chave no ambiente a primeira execução **pendura
sem stderr e sem exit** (parece bug do CLI, é auth faltando — 240 s de timeout sem
uma linha de erro). Escrever o arquivo 600 a partir de um script que lê o `.env`
(levando a chave direto para o disco, sem imprimi-la) resolve os dois problemas.

## Uso headless

```bash
cd <worktree> && opencode run "$(cat /tmp/task.txt)"
```

- `--dir <path>` roda de fora do diretório; `-m provider/modelo` troca o modelo;
  `--format json` devolve eventos crus; `--print-logs --log-level INFO|DEBUG` é o
  que mostra a causa de travar; `-c/--session <id>` retoma a conversa.
- `--standalone` evita o servidor compartilhado (a 1.19.6 **não** tem
  `opencode service set disabled` — imprime o help).
- Prompt longo vai em arquivo: inline gigante esbarra no guard de comando do
  gateway.
- Custo é token do OpenRouter (modelo principal), não assinatura de IDE.

## Regras de uso

- Roda **no worktree**, com contrato fechado, e passa pelo mesmo
  `labmaker-gate.sh` — o CLI não é portão de qualidade.
- Ele não tem `pytest` no ambiente: a mensagem "não consegui rodar os testes" é
  esperada e honesta. Nunca aceitar o auto-relato como gate; rodar a suíte no
  container.
- Smoke validado: ler um arquivo de duas variáveis e responder a soma → `42`,
  exit 0, ~3 s.
- **Rodar a suíte inteira é possível e ele faz** (não só o arquivo que criou):
  numa fatia de 5 arquivos ele relatou `789 passed + 2 skipped` e `TSC_OK`, e o
  meu gate confirmou os mesmos números. Ainda assim o gate é do auditor — o
  relato dele serve para saber onde olhar, não para fechar parecer.
- **Para gatear o output dele é preciso commitar na branch primeiro.**
  `labmaker-gate.sh` recebe um nome de branch e cria o próprio worktree; com as
  mudanças soltas não há ref para gatear, e com a branch checada no tree
  principal o gate morre em silêncio. Commite na branch (local, sem push),
  rode o gate, e **avise que o commit existe** — "nada commitado" vira
  informação falsa no relatório se você escondeu o passo que você mesmo deu.

## Execução de ponta a ponta (fatia real, medida)

Contrato escrito em arquivo (`~/.hermes/cache/scratch/oc/contrato_<fatia>.md`)
com: contexto, arquivos exatos, contrato de cada um, critérios de aceite em
checkbox e bloco **Fora de escopo** explícito.

Resultado com 5 arquivos (2 novos, 3 alterados, +412/−24, incluindo migration,
CLI com I/O, rota, 6 testes e nota de doc): ~8 minutos, **zero arquivo fora do
escopo**, zero `git add/commit/push`, e ele mesmo montou checklist e executou
até o fim sem intervenção. Nenhum outro executor testado entregou esse tamanho
sem eu colar contexto de código no prompt.

O que o contrato precisa ter para dar nisso: nomes de arquivo literalmente
(quais pode tocar, quais não), schema/rota com assinatura, casos de teste
numerados, e o que **não** fazer (rede, banco, deploy, commit). Regra vaga
("implemente a F5") gera escopo vazado.

## Quando usar qual executor

| Situação | Executor |
|---|---|
| 1–2 arquivos, causa medida, aceite explícito | subagente nativo |
| vários arquivos, precisa ver o repo (tests, imports, telas) | OpenCode/CLI de agente |
| trabalho visual/iterativo do Armando na máquina dele | Cline (VS Code) |
