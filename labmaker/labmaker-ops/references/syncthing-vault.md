# Syncthing do vault na VPS

Operação da sincronização de `~/vault-labmaker` por Syncthing sobre a tailnet. A VPS fala com notebook e celular; a topologia aprovada é **vault apenas entre celular e VPS** (o celular não é device do notebook, para poupar bateria e evitar `.sync-conflict`). Relays, global announce, local announce e NAT ficam desligados nos dois lados: a conexão é direta pela tailnet.

## Verificar o estado real pela REST local

Não confie no que o app do celular mostra. Leia a API key do próprio config e consulte a REST da VPS:

```bash
python3 - <<'PY'
import json, urllib.request, xml.etree.ElementTree as ET
cfg = ET.parse('/home/armando/.local/state/syncthing/config.xml').getroot()
key = cfg.find('gui/apikey').text
base = 'http://100.91.100.84:8384'
req = urllib.request.Request(base + '/rest/system/connections', headers={'X-API-Key': key})
print(urllib.request.urlopen(req, timeout=10).read().decode())
PY
```

Checar um device específico e a pasta:

- `GET /rest/system/connections` → o campo `connections` é um **dict indexado por deviceID**, não uma lista. Faça `connections.values()` ou filtre por chave; iterar como lista dá `AttributeError: 'str' object has no attribute 'get'`.
- `GET /rest/db/completion?device=<deviceID>&folder=vault-labmaker` → estado do device: `completion`, `globalItems`, `globalBytes`, `needItems`, `needBytes`, `needDeletes`, `remoteState`.
- `GET /rest/db/status?folder=vault-labmaker` → estado local da pasta: `state` (`idle` é o normal), `globalFiles`, `globalDirectories`, `globalTotalItems`, `needTotalItems`, `errors`, `pullErrors`, `sequence`, `version`.
- `GET /rest/cluster/pending/devices` e `/rest/cluster/pending/folders` → pendências de pareamento. `/rest/cluster/pending` retorna **404** nessa build; use os dois endpoints separados.

Pasta saudável: `state=idle`, `needItems=0`, `needBytes=0`, `needTotalItems=0`, `errors=0` e `pending_devices={}`. Device saudável: `connected=true`, `completion=100`, `needItems=0`, `needBytes=0`. `remoteState: "unknown"` com `needItems=0` não indica pendência — é só o remoto sem reporte recente.

## Aceitar um device novo na VPS

Device pendente aparece em `/rest/cluster/pending/devices` com o deviceID e o nome do aparelho, mas aceitar pela API/CLI é menos confiável que editar o config com o serviço parado. Procedimento:

1. Pare o serviço do usuário: `systemctl --user stop syncthing`.
2. Faça backup do config: `cp ~/.local/state/syncthing/config.xml ~/.local/state/syncthing/config.xml.bak-<motivo>`.
3. Edite o XML via Python: acrescente um `<device id="<DEVICE_ID>" name="..." ...>` no bloco `<device>` e inclua o deviceID na lista `<devices>` de cada `<folder>` que deve ser compartilhada.
4. Reinicie: `systemctl --user start syncthing`.
5. Verifique pela REST que o device aparece em `/rest/system/connections` com `connected=true` e que a pasta segue `idle`.

O device precisa aceitar a pasta no próprio app. A verificação final é `completion=100` com `needItems=0`/`needBytes=0` — não o status do app.

## Configuração durável

- GUI da VPS **apenas** no IP da tailnet (`http://<ip-tailscale-vps>:8384`); GUI do notebook restrita a `127.0.0.1:8384`.
- Desligados em todos os nós: `globalAnnounceEnabled=false`, `relaysEnabled=false`, `localAnnounceEnabled=false`, `natEnabled=false`.
- A pasta do notebook é `~/Obsidian/vault-labmaker`; não tocar na pasta antiga `~/vault-labmaker` do notebook (mantida intacta).
- `.stignore` fica **fora do Git** (`git rm --cached .stignore` + entrada no `.gitignore`), senão a sincronização diverge do backup.
- O cron antigo `sync-vault-prof.sh` fica comentado no crontab da VPS; o backup do vault no GitHub segue pelo cron `vault-github-backup.sh` (a cada 6 h), não por commit/push manual.
- Endereços fixos dos nós na tailnet: VPS `tcp://<ip-vps>:22000`, notebook `tcp://<ip-prof>:22000`, celular `tcp://<ip-moto>:22000`.
