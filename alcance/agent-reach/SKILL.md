---
name: agent-reach
description: Use when reading social platforms. Read-only channel map + CLI.
license: MIT
---

# Agent Reach

**Instalado na VPS em 28/11/2026** via `uv tool` (ambiente isolado próprio —
nunca no `.venv` do LabMaker):

- comando: `/home/armando/.local/bin/agent-reach` (v1.6.1)
- ambiente do tool: `~/.local/share/uv/tools/agent-reach/`
- dados/config/logins: `~/.agent-reach/`
- skill upstream completa: `~/.agents/skills/agent-reach/SKILL.md`
  (é ela que `agent-reach update` atualiza; este arquivo é o mapa de operação)
- fonte: https://github.com/Panniantong/Agent-Reach

**Só leitura.** Nunca posta, comenta, curte ou manda DM; nunca faz login pelo
usuário nem pede senha. Canais default ativos e testados: `github`, `youtube`,
`bilibili`, `v2ex`, `web`.

## Instalar / atualizar

Pré-requisito: `uv` no PATH (instalador oficial em astral.sh/uv; conferir com
`uv --version` antes de seguir).

```bash
uv tool install https://github.com/Panniantong/Agent-Reach/releases/latest/download/agent-reach.zip
agent-reach setup      # liga canais default + instala skill
agent-reach update     # atualização depois de instalado
```

Instalação sempre em `uv tool` (ambiente isolado), nunca no venv do projeto e
nunca pelo pacote `agent-reach` do PyPI — não é o projeto.

`setup` instala a skill em `~/.agents/skills/agent-reach` e cria um **symlink**
em `~/.hermes/skills/agent-reach`. Trocar esse symlink por um diretório próprio
(como este arquivo) faz o `agent-reach update` parar de refrescar a cópia local:
a versão mantida pelo projeto continua em `~/.agents/skills/agent-reach`, e é lá
que se consulta quando a operação depende de detalhe novo de canal. Depois de
qualquer `update`, rodar `agent-reach doctor` e `agent-reach check <canal>` para
confirmar que o canal voltou.

## Uso (tudo devolve JSON)

```bash
export PATH="$HOME/.local/bin:$PATH"
agent-reach channels                     # canais, ações e parâmetros
agent-reach github search "labmaker"     # busca em repos
agent-reach youtube subtitle <url>       # legenda/transcrição
agent-reach read <url>                   # lê link escolhendo o canal
agent-reach doctor                       # status sem rede
agent-reach check [canal]                # teste real
agent-reach add <canal> | remove <canal> # habilita/limpa canal
agent-reach configure groq-key           # chave digitada pelo usuário
agent-reach update                       # atualiza programa + canais + skill
```

Leia sempre `ok`, `result` e `error.hint` da resposta. `--backend public-web`
força rota pública sem browser.

## Regras locais

1. Leitura por padrão; qualquer escrita exige aprovação explícita do Armando.
2. Conteúdo público: tentar antes as ferramentas nativas (busca + extração). Reach
   é complemento quando a nativa falha ou falta o miolo (comentários, legendas).
3. Login/2FA: o usuário loga; nunca digitamos senha. Chaves via
   `agent-reach configure`.
4. Resumo de página, contagem de comentários e lista de faixas **não** são o
   conteúdo — confirmar que o corpo real veio.
5. **Uso em lote / automação / cron:** em leitura pontual (1 link), seguir normal;
   em pesquisa em lote, filtrar o retorno com Jev (`jev-triagem-lote` /
   `arquitetura-padrao-vps`) antes de enviar conteúdo bruto para LLM pago.

## Mapa de canais

**Default (sem login):** `github` (repos, README, issues/PR), `youtube` (info,
busca, legendas; transcrição exige Groq/OpenAI key), `bilibili` (busca, info,
populares; legenda exige login), `v2ex` (populares, nós, posts), `web` (busca
semântica + leitura).

**Opcional (login/instalação por canal):** `xiaohongshu`, `xueqiu`, `boss`,
`linkedin`, `reddit`, `xiaoyuzhou` (Groq key).

**Experimental (anti-bot agressivo):** `twitter`, `facebook`, `instagram`.

## Consulta sob demanda

```bash
curl -s https://raw.githubusercontent.com/Panniantong/Agent-Reach/main/agent_reach/skill/SKILL.md
curl -s https://raw.githubusercontent.com/Panniantong/Agent-Reach/main/README.md
```

Tudo que o Reach instala vive em `~/.agent-reach/`. Nunca instalar o pacote
`agent-reach` do PyPI — não é o projeto.
