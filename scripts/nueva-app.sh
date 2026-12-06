#!/usr/bin/env bash
# Crea una app nueva a partir de esta plantilla, de principio a fin:
#
#   ./scripts/nueva-app.sh <nombre> ["Nombre bonito"] [--sin-publicar] [--zona tramuntana.dev]
#
#   1. Repositorio privado enguillem/<nombre> desde la plantilla (gh), en ~/code/<nombre>
#   2. Puerto y subred de Docker libres (mira lo que esta escuchando y los .env
#      de todos los proyectos de ~/code)
#   3. .env con contraseñas y claves al azar (permisos 600)
#   4. Renombra: proyecto de Docker, base de datos, titulo y la app Android
#   5. Tests, arranque, copia nocturna en el cron
#   6. Publica <nombre>.<zona> con dnstools (salvo --sin-publicar)
#
# Se puede lanzar desde cualquier sitio: no toca la plantilla.
set -euo pipefail

PLANTILLA="${PLANTILLA_REPO:-canalenguillem/plantilla-app}"
CODIGO="${CODIGO_DIR:-$HOME/code}"
fallo() { echo "[nueva-app] ERROR: $*" >&2; exit 1; }
paso() { echo; echo "[nueva-app] $*"; }

NOMBRE=""; BONITO=""; PUBLICAR=1; ZONA="enguillem.es"
while [ $# -gt 0 ]; do
  case "$1" in
    --sin-publicar) PUBLICAR=0 ;;
    --zona) ZONA="$2"; shift ;;
    -*) fallo "opcion desconocida: $1" ;;
    *) if [ -z "$NOMBRE" ]; then NOMBRE="$1"; elif [ -z "$BONITO" ]; then BONITO="$1"; else fallo "sobra: $1"; fi ;;
  esac
  shift
done
[ -n "$NOMBRE" ] || fallo "uso: nueva-app.sh <nombre> [\"Nombre bonito\"] [--sin-publicar] [--zona dominio]"
[[ "$NOMBRE" =~ ^[a-z][a-z0-9-]{1,30}$ ]] || fallo "el nombre va en minusculas, con letras, numeros y guiones (sera el subdominio y el repo)"
BONITO="${BONITO:-$NOMBRE}"
DESTINO="$CODIGO/$NOMBRE"
[ -e "$DESTINO" ] && fallo "ya existe $DESTINO (si es de un intento que fallo, borrala: rm -rf $DESTINO)"
DUENO="${PLANTILLA%%/*}"
REMOTO="git@github.com:$DUENO/$NOMBRE.git"
if [ "$PUBLICAR" -eq 1 ]; then
  [ -f "$HOME/.config/dnstools/credenciales" ] || fallo "falta ~/.config/dnstools/credenciales (o usa --sin-publicar)"
  if getent hosts "$NOMBRE.$ZONA" >/dev/null 2>&1; then fallo "$NOMBRE.$ZONA ya existe en el DNS"; fi
fi

# --- 1. Repositorio ---
paso "creando el repositorio privado desde $PLANTILLA..."
cd "$CODIGO"
# Crear y clonar van por separado: si gh crea el repo pero el clon le falla,
# no queda una carpeta a medias, y se puede relanzar con el repo ya creado
EN_GITHUB=0
if command -v gh >/dev/null; then
  if ERROR_GH=$(gh repo create "$DUENO/$NOMBRE" --private --template "$PLANTILLA" 2>&1); then
    EN_GITHUB=1
  elif gh repo view "$DUENO/$NOMBRE" >/dev/null 2>&1; then
    # Ya existe (un intento anterior que fallo despues de crearlo). Solo se
    # aprovecha si esta recien sacado de la plantilla: nunca uno con trabajo
    COMMITS=$(gh api "repos/$DUENO/$NOMBRE/commits?per_page=3" --jq length 2>/dev/null || echo 0)
    [ "$COMMITS" -le 2 ] || fallo "ya existe el repo $DUENO/$NOMBRE en GitHub y tiene trabajo: elige otro nombre"
    echo "[nueva-app] el repo $DUENO/$NOMBRE ya existe (de un intento anterior): lo aprovecho"
    EN_GITHUB=1
  else
    echo "[nueva-app] gh: $(echo "$ERROR_GH" | tail -1)"
  fi
fi
if [ "$EN_GITHUB" -eq 1 ]; then
  # GitHub tarda unos segundos en copiar la plantilla: el clon puede llegar vacio
  for _ in $(seq 1 10); do
    rm -rf -- "${DESTINO:?}"
    git clone -q "$REMOTO" "$DESTINO" 2>/dev/null && [ -f "$DESTINO/docker-compose.yml" ] && break
    sleep 3
  done
  [ -f "$DESTINO/docker-compose.yml" ] || fallo "el repo $DUENO/$NOMBRE existe pero no se puede clonar o sigue vacio; prueba: git clone $REMOTO"
else
  # Sin permiso para crear repos (token de grano fino): se copia la plantilla
  # por SSH con la historia limpia y el repo vacio se crea a mano en GitHub
  echo "[nueva-app] gh no puede crear el repo: copio la plantilla y el repo lo creas tu"
  git clone -q --depth 1 "git@github.com:$PLANTILLA.git" "$DESTINO"
  rm -rf -- "${DESTINO:?}/.git"
  git -C "$DESTINO" init -q -b main
  git -C "$DESTINO" add -A
  git -C "$DESTINO" commit -qm "Desde la plantilla $PLANTILLA"
  git -C "$DESTINO" remote add origin "$REMOTO"
fi
cd "$DESTINO"

# --- 2. Puerto y subred libres ---
paso "buscando puerto y subred libres..."
USADOS=$( { ss -ltnH | awk '{print $4}' | sed -E 's/.*:([0-9]+)$/\1/';
            grep -hsE '^[A-Z_]*PORT=' "$CODIGO"/*/.env | cut -d= -f2; } | sort -un)
PUERTO=""
for p in $(seq 8100 8999); do
  echo "$USADOS" | grep -qx "$p" || { PUERTO=$p; break; }
done
[ -n "$PUERTO" ] || fallo "no hay puertos libres entre 8100 y 8999"

REDES=$( { docker network ls -q | xargs -r docker network inspect --format '{{range .IPAM.Config}}{{.Subnet}} {{end}}';
           grep -hsE '_SUBNET=' "$CODIGO"/*/.env "$CODIGO"/*/.env.example | cut -d= -f2;
           grep -hsoE '10\.213\.[0-9]+\.0/24' "$CODIGO"/*/docker-compose*.yml; } | tr ' ' '\n' | grep -oE '^10\.213\.[0-9]+' | sort -u)
SUBRED=""
for x in $(seq 2 254); do
  echo "$REDES" | grep -qx "10.213.$x" || { SUBRED="10.213.$x.0/24"; break; }
done
[ -n "$SUBRED" ] || fallo "no quedan subredes 10.213.X.0/24 libres"
echo "[nueva-app] puerto $PUERTO, subred $SUBRED"

# --- 3. .env con secretos al azar ---
paso "creando .env..."
BD="${NOMBRE//-/_}"
NOMBRE="$NOMBRE" BONITO="$BONITO" PUERTO="$PUERTO" SUBRED="$SUBRED" BD="$BD" python3 - <<'PY'
import os, secrets
al_azar = lambda n: secrets.token_urlsafe(n)
valores = {
    "COMPOSE_PROJECT_NAME": os.environ["NOMBRE"],
    "APP_NOMBRE": os.environ["BONITO"],
    "APP_PORT": os.environ["PUERTO"],
    "APP_SUBNET": os.environ["SUBRED"],
    "MARIADB_ROOT_PASSWORD": al_azar(24),
    "MARIADB_DATABASE": os.environ["BD"],
    "MARIADB_USER": os.environ["BD"][:32],
    "MARIADB_PASSWORD": al_azar(24),
    "JWT_SECRET_KEY": al_azar(64),
    "ADMIN_PASSWORD": al_azar(12),
    "BACKUP_REMOTO": f"guillem@192.168.1.46:D:/backups/{os.environ['NOMBRE']}",
}
salida = []
for linea in open(".env.example"):
    clave = linea.split("=", 1)[0]
    if "=" in linea and not linea.startswith("#") and clave in valores:
        linea = f"{clave}={valores[clave]}\n"
    salida.append(linea)
fd = os.open(".env", os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
with os.fdopen(fd, "w") as f:
    f.writelines(salida)
PY

# --- 4. Renombrar ---
paso "poniendo el nombre..."
sed -i "s/\"name\": \"plantilla-frontend\"/\"name\": \"$NOMBRE-frontend\"/" frontend/package.json frontend/package-lock.json
PAQUETE="es.enguillem.${NOMBRE//-/}"
sed -i "s|^apiBase=.*|apiBase=https://$NOMBRE.$ZONA/api|" android/gradle.properties
./android/renombrar.sh "$PAQUETE" "$BONITO" >/dev/null
# La primera linea del CLAUDE.md y del README dicen que app es
sed -i "1s/.*/# $BONITO/" README.md
sed -i "s#^Esta es la plantilla.*\$#Esta app ($BONITO) salio de la plantilla $PLANTILLA.#" CLAUDE.md
git add -A
git commit -qm "$BONITO: nombre, paquete Android y dominio"
SUBIDO=1
git push -q -u origin main 2>/dev/null || SUBIDO=0

# --- 5. Tests y arranque ---
paso "tests..."
./scripts/tests.sh >/dev/null || { ./scripts/tests.sh | tail -30; fallo "los tests fallan"; }
paso "arrancando..."
./scripts/desplegar.sh --sin-tests
./scripts/instalar-cron.sh

# --- 6. Publicar ---
if [ "$PUBLICAR" -eq 1 ]; then
  paso "publicando..."
  ./scripts/publicar.sh "$NOMBRE" "$ZONA"
  URL="https://$NOMBRE.$ZONA"
else
  URL="http://$(hostname -I | awk '{print $1}'):$PUERTO"
fi

cat <<FIN

[nueva-app] lista: $URL
  carpeta:    $DESTINO
  repo:       https://github.com/$DUENO/$NOMBRE (privado)
  entrar:     admin, con la contraseña de ADMIN_PASSWORD en $DESTINO/.env
  android:    paquete $PAQUETE (cd android && ./crear-clave.sh && ./compilar.sh assembleRelease)
  google:     para entrar con Google, crea un cliente OAuth con el origen $URL y pon GOOGLE_CLIENT_ID en .env
FIN
if [ "$SUBIDO" -eq 0 ]; then
  cat <<AVISO

[nueva-app] FALTA el repo en GitHub: crealo vacio y privado con el nombre
  $NOMBRE en https://github.com/new (sin README) y despues:
  cd $DESTINO && git push -u origin main
AVISO
fi
