# Capacidade da VPS — medir antes de pagar mais

Gatilho: "estou pagando caro?", "preciso de mais RAM?", troca de provedor,
build/agente falhando por memória. Responder com número, nunca com impressão.

## 1. Medir o que existe (5 min)

```bash
nproc; free -m; df -h /; docker stats --no-stream
systemd-detect-virt                 # kvm/xen — e não "bare metal"
. /etc/os-release; echo "$PRETTY_NAME"
```

O que ler primeiro: **swap em uso com RAM ainda "disponível"** = já houve pico
(RAM total 3,9 Gi, 1,7 Gi usada, 2,1 Gi disponível e **564 MB de swap** é o
retrato de um servidor apertado, não folgado). `free -m` coluna *available*, não
*free*: cache derruba `free` a quase zero sem indicar problema.

Depois, a curva — 1 amostra não decide nada:

```bash
~/.local/bin/labmaker-medicao.sh        # + crontab "0 */2 * * *"
column -s, -t ~/labmaker/metricas/consumo_*.csv | tail -20
```

Procurar: pico de `ram_avail_mb`, `swap_used_mb` acima de zero, MB por container
(`labmaker_api` ~750 MB; banco e nginx são baratos) e `disco_pct` durante os
builds. Sete dias resolvem a dúvida; 12 h já mostram tendência.

## 2. Comparar provedor — do site ao carrinho

1. Página de planos oficial do provedor atual **e** do candidato; anotar vCPU,
   RAM, disco NVMe, banda e se o backup está incluso.
2. **Abrir o carrinho** (sem comprar): é o único lugar que mostra o total real
   em BRL com a linha de impostos/IVA. Cartão de plano mostra preço "a partir de".
3. **O preço que importa é o de RENOVAÇÃO**, não o promocional. Promoção de VPS
   quase sempre exige **24 meses adiantados**; comparar o mensal promocional do
   candidato com o mensal atual do Armando é comparação errada.
4. Checar **datacenter**: para SC, o checkout da Hostinger lista "Brasil — melhor
   latência 4 ms" (vs 124 ms EUA). Sem DC no Brasil, o ganho de RAM vira perda
   de latência.
5. Fazer a conta por GB de RAM (`preço mensal / GB`) e por mês de contrato.
   Exemplo de leitura (preços mudam toda semana — reconferir, nunca citar de
   memória): o plano de 8 GB do candidato saía por menos da metade do plano de
   4 GB atual no ciclo promocional, e **mais barato que o degrau de 6 GB do
   provedor atual mesmo no preço de renovação** — o que torna o "meio-termo" do
   provedor atual a pior compra dos três.

Não comprar nada: o carrinho abandonado não gera pedido. Se pedirem para
"confirmar o valor", o entregável é a tela do resumo com o total e a linha de
impostos.

### O que "24 meses adiantados" significa na prática

- É **pré-pagamento do período inteiro**, não mensalidade: o valor cheio sai no
  checkout (o parcelamento em até 12x é do emissor do cartão; o provedor recebe
  integral).
- Preço travado pelo período; ao fim, **renovação automática** pelo preço vigente
  no cartão salvo — quem não quer o ciclo seguinte precisa cancelar antes.
- Janela de reembolso: **30 dias corridos da data do pagamento** (vale também
  para renovação). Depois disso não há devolução proporcional do tempo não usado.
- Upgrade de plano **não** é reembolsável na maioria dos provedores: contratar o
  tamanho certo de primeira evita pagar duas vezes.
- Cobrança de empresa estrangeira pode receber **IOF do cartão** (~3,5%) mesmo
  com preço exibido em BRL — checar na fatura, o checkout não mostra.
- Uso estratégico da janela: contratar, migrar na primeira semana, rodar a stack
  com o seed de demonstração e o piloto por 2–3 semanas, e decidir dentro dos 30
  dias. É a única forma de testar o provedor sem risco financeiro.

## 3. Regra de decisão

- **Ficar e subir de plano no painel** = risco zero, efeito em minutos. Serve
  quando o gargalo é RAM e o preço do degrau seguinte é aceitável.
- **Migrar de provedor** só se a permanência esperada for da ordem do contrato
  (24 meses). Abaixo disso, a janela de migração + risco come a economia.
- **8 GB para um host que usa 1,7 GB** é exagero se o pico não passa de 3 GB: aí
  o problema é disciplina de execução (build + agente + browser juntos), não o
  plano. Serializar primeiro, comprar depois.
- Disco é o recurso que estoura primeiro neste projeto (builds de 2 GB por
  imagem): limpeza automatizada antes de upgrade de plano.

## 4. Se for migrar — checklist de janela

1. **Acesso sem senha no chat:** usar chave SSH temporária dedicada à migração
   (nunca colar credencial administrativa no chat) e revogá-la ao concluir o
   cutover.
2. **Base antes da proteção de rede:** configurar timezone, pacotes base, swap
   (ex.: 2 GB mesmo em host de 8 GB para absorver picos) e usuário operacional
   com `loginctl enable-linger`. Só ativar firewall e endurecer acesso remoto
   mantendo a sessão de console web aberta como escape até validar o novo login.
   - Se o acesso remoto passar a dar timeout enquanto ICMP responde, comparar
     RTT e TTL com a medição inicial (salto de RTT com queda de TTL indica
     troca de rota ou filtro de borda/DDoS) e conferir no console local:
     `systemctl is-active ssh; ss -tlnp | grep :22; ufw status; fail2ban-client status sshd`.
3. `pg_dump` do `labmaker_db` + cópia de volumes e do `.env` (nunca versionado).
4. Inventário: `docker compose config`, nomes de volume, rede `armando_default`.
5. Destino: Docker + compose, mesma versão de imagem (tags anotadas), `.env`
   com os mesmos valores, DNS/Cloudflare Tunnel reapontado.
   - Imagens puxadas por digest (`repo:tag@sha256:...`) aparecem como
     `repo:<none>` em `docker images`: criar a tag local a partir do ID em uso
     (`docker inspect <container> --format '{{.Config.Image}} | {{.Image}}'` →
     `docker tag <sha256> <repo:tag>`) para que scripts de backup/validação
     reutilizem a imagem local sem pull externo.
   - Transferir as chaves de deploy de repositório e a configuração SSH do
     cliente da origem (preservando intacto o controle de acesso de entrada do
     destino) e mesclar os registros de hosts conhecidos (sem isso, `git push`
     falha por chave ausente ou host desconhecido).
   - Copiar scripts operacionais fora do git (ex.: `~/labmaker/vault/*`,
     `~/ops/*`, `~/.local/bin/labmaker-*.sh`) e validar a presença apenas dos
     nomes das variáveis exigidas no `.env` (sem imprimir valores) antes de
     testá-los.
6. Subir, `readiness: ready`, rodar o roteiro de QA mobile na porta 3000 e só
   então desligar a origem.
   - Se o Hermes também migrar: atualizar `webapp.public_url`, reconfigurar
     `tailscale serve` para o novo hostname e **trocar a URL do servidor no app
     mobile** (URL antiga apontando para gateway parado devolve `HTTP 502`).
   - **Agendamentos:** conferir existência de cada script-alvo no destino
     **antes** de instalar; ativar só os que existem e listar os faltantes
     (evita jobs falhando em silêncio). Rodar `indexar.sh` logo após
     copiar/atualizar notas do vault.
   - Atualizar a nota de infra (`40-operacao/infra-vps-e-servicos.md`) com o
     papel novo da origem (rollback) e o novo hostname em todos os serviços
     secundários (ex.: `orbita-control`, `ds-english`).
7. Manter a origem ligada por alguns dias como rollback (custa pouco e salva o
   fim de semana).
