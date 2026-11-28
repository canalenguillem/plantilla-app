#!/usr/bin/env bash
# Publica la app en internet con dnstools (https://dnstools.enguillem.es): crea
# el registro en Cloudflare y el proxy con HTTPS en nginxServer (192.168.1.25)
# apuntando a este servidor y al puerto APP_PORT.
#
#   ./scripts/publicar.sh miapp                  -> miapp.enguillem.es
#   ./scripts/publicar.sh miapp tramuntana.dev   -> miapp.tramuntana.dev
#
# Los datos para entrar en dnstools van en ~/.config/dnstools/credenciales
# (DNSTOOLS_USER y DNSTOOLS_PASSWORD, permisos 600), nunca en el repositorio.
set -euo pipefail
source "$(dirname "$0")/_comun.sh"
leer_env

SUB="${1:-}"; ZONA="${2:-enguillem.es}"
[ -n "$SUB" ] || fallo "uso: ./scripts/publicar.sh <subdominio> [zona]"
CRED="$HOME/.config/dnstools/credenciales"
[ -f "$CRED" ] || fallo "falta $CRED con DNSTOOLS_USER y DNSTOOLS_PASSWORD"
[ "$(stat -c %a "$CRED")" = "600" ] || fallo "$CRED tiene que tener permisos 600 (chmod 600 $CRED)"
# La IP de este servidor en la LAN: la que usa para salir
IP_LOCAL="${PUBLICAR_IP:-$(ip -4 route get 1.1.1.1 | awk '{for(i=1;i<=NF;i++) if($i=="src") print $(i+1)}')}"
DESTINO="$IP_LOCAL:$APP_PORT"

echo "[publicar] $SUB.$ZONA -> $DESTINO (Cloudflare + nginxServer + certificado; puede tardar un par de minutos)"
CRED="$CRED" SUB="$SUB" ZONA="$ZONA" DESTINO="$DESTINO" python3 - <<'PY'
import json, os, sys, urllib.error, urllib.request

API = os.environ.get("DNSTOOLS_API", "https://dnstools.enguillem.es/api")
cred = {}
for linea in open(os.environ["CRED"]):
    if "=" in linea and not linea.startswith("#"):
        k, v = linea.strip().split("=", 1)
        cred[k] = v

def pedir(metodo, ruta, cuerpo=None, token=None, espera=60):
    datos = json.dumps(cuerpo).encode() if cuerpo is not None else None
    r = urllib.request.Request(API + ruta, data=datos, method=metodo, headers={"Content-Type": "application/json"})
    if token:
        r.add_header("Authorization", f"Bearer {token}")
    try:
        with urllib.request.urlopen(r, timeout=espera) as resp:
            return json.loads(resp.read() or "null")
    except urllib.error.HTTPError as e:
        detalle = e.read().decode(errors="replace")[:300]
        sys.exit(f"[publicar] dnstools ha respondido {e.code}: {detalle}")

token = pedir("POST", "/auth/login", {"username": cred["DNSTOOLS_USER"], "password": cred["DNSTOOLS_PASSWORD"]})["access_token"]
zonas = pedir("GET", "/zones", token=token)
zona = next((z for z in zonas if z.get("name") == os.environ["ZONA"]), None)
if zona is None:
    sys.exit(f"[publicar] dnstools no gestiona la zona {os.environ['ZONA']}: {[z.get('name') for z in zonas]}")
res = pedir("POST", "/records", {"zone_id": zona["id"], "name": os.environ["SUB"], "target": os.environ["DESTINO"]}, token=token, espera=400)
nginx = res.get("nginx") or {}
print(f"[publicar] DNS: {res.get('name')} -> {res.get('public_ip')}")
if not nginx.get("ok"):
    sys.exit(f"[publicar] nginx/certificado ha fallado: {(nginx.get('stderr') or '')[-400:]}")
print("[publicar] nginx y certificado listos")
PY

echo "[publicar] comprobando https://$SUB.$ZONA ..."
for _ in $(seq 1 30); do
  if curl -fsS "https://$SUB.$ZONA/api/salud" >/dev/null 2>&1; then
    echo "[publicar] publicada: https://$SUB.$ZONA"
    exit 0
  fi
  sleep 5
done
fallo "https://$SUB.$ZONA todavia no responde (el DNS puede tardar unos minutos en propagarse)"
