---
name: agent-reach
description: Use when reading social platforms. Read-only channel map.
license: MIT
---

# Agent Reach

**Fonte oficial:** https://github.com/Panniantong/Agent-Reach
Skill upstream: `agent_reach/skill/SKILL.md` —
https://raw.githubusercontent.com/Panniantong/Agent-Reach/main/agent_reach/skill/SKILL.md
Instalação: https://raw.githubusercontent.com/Panniantong/Agent-Reach/main/docs/install.md
(nunca instalar o pacote `agent-reach` do PyPI — não é o projeto).

Um comando lê todos os canais: `agent-reach`. **Só leitura**: nunca posta, comenta,
curte ou manda DM; nunca faz login pelo usuário nem pede senha.

## Regras locais

1. Leitura por padrão; qualquer escrita exige aprovação explícita do Armando.
2. Conteúdo público: tentar antes as ferramentas nativas (busca + extração). Reach
   é o complemento quando a nativa falha ou falta o miolo (comentários, legendas).
3. Login/2FA: cofre de credenciais, decisão do usuário. Nunca digitar senha.
4. Resumo da página, contagem de comentários e lista de faixas de legenda **não**
   são o conteúdo — verificar se o corpo real veio.

## Mapa de canais

**Default (funciona sem login):**
- `bilibili` — busca, info de vídeo, populares, legendas (legenda exige login)
- `v2ex` — populares, nós, posts e respostas, usuário
- `github` — buscar repos, ler repo/README, issues e PRs com comentários
- `youtube` — info, busca, legendas, transcrição de áudio (Groq/OpenAI key)
- `web` — busca e leitura web (rede de segurança)

**Opcional (exige login/instalação por canal):**
- `xiaohongshu` — busca de notas, corpo, comentários
- `xueqiu` — cotações em tempo real, busca de ação, posts/ações em alta
- `boss` — vagas e descrição de vaga
- `xiaoyuzhou` — transcrição de podcast (Groq key)
- `linkedin` — vagas e detalhe (público sem login; busca interna exige login)
- `reddit` — posts, corpo, comentários, subreddit

**Experimental (anti-bot agressivo, pode quebrar):**
- `twitter` — busca de tweets, perfil, tweets do usuário, thread
- `facebook` — busca e perfil de página
- `instagram` — busca de usuário, perfil, posts

## Gestão

| Pedido | Efeito |
|---|---|
| "status do Agent Reach" | canais disponíveis/quebrados |
| "adicionar/remover <canal>" | instala ou limpa o canal |
| "login expirou" / "trocar conta" / "sair" | abre ou limpa a sessão (usuário loga) |
| "atualizar Agent Reach" | atualiza programa + ferramentas |
| "desinstalar" | lista o que será apagado e espera confirmação |

## Consulta sob demanda

```bash
curl -s https://raw.githubusercontent.com/Panniantong/Agent-Reach/main/agent_reach/skill/SKILL.md
curl -s https://raw.githubusercontent.com/Panniantong/Agent-Reach/main/README.md
```

Tudo que o Reach instala vive em `~/.agent-reach/`.
