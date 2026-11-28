#!/usr/bin/env bash
# Copia de seguridad: base de datos, ficheros subidos (/data) y el .env.
#
#   ./scripts/backup.sh               copia, la verifica y la manda al Windows
#   ./scripts/backup.sh --no-verify   sin verificar (mas rapida)
#   ./scripts/backup.sh --sin-remoto  solo local
#   ./scripts/backup.sh --quiet       sin salida salvo errores (para cron)
#
# Local: BACKUP_DIR (por defecto ~/backups/<proyecto>), carpetas con fecha, se
# guardan las BACKUP_KEEP mas recientes. Remoto: si BACKUP_REMOTO tiene algo
# (p. ej. guillem@192.168.1.46:D:/backups/miapp), se copia alli por scp.
set -euo pipefail
source "$(dirname "$0")/_comun.sh"
leer_env

VERIFICAR=1; SILENCIOSO=0; REMOTO=1
for arg in "$@"; do
  case "$arg" in
    --no-verify) VERIFICAR=0 ;;
    --quiet) SILENCIOSO=1 ;;
    --sin-remoto) REMOTO=0 ;;
    *) fallo "opcion desconocida: $arg" ;;
  esac
done
log() { [ "$SILENCIOSO" -eq 1 ] || echo "$@"; }

PROYECTO="${COMPOSE_PROJECT_NAME:-$(basename "$RAIZ")}"
DESTINO="${BACKUP_DIR:-$HOME/backups/$PROYECTO}"
CONSERVAR="${BACKUP_KEEP:-14}"
SELLO="$(date +%Y-%m-%d_%H%M%S)"
CARPETA="${DESTINO:?}/${SELLO:?}"
SQL() { docker compose exec -T db mariadb -u root -p"$MARIADB_ROOT_PASSWORD" "$@"; }

docker compose ps --status running --services 2>/dev/null | grep -qx db || fallo "el servicio db no esta en marcha"
mkdir -p "$CARPETA"
# Lleva secretos (.env) y datos: solo para el usuario
chmod 700 "$DESTINO" "$CARPETA"
log "[backup] $SELLO -> $CARPETA"

# --single-transaction: copia consistente sin bloquear la app
docker compose exec -T db mariadb-dump -u root -p"$MARIADB_ROOT_PASSWORD" \
  --single-transaction --routines --triggers --events --databases "$MARIADB_DATABASE" \
  | gzip > "$CARPETA/db.sql.gz"
[ -s "$CARPETA/db.sql.gz" ] || fallo "el volcado esta vacio"

if docker compose ps --status running --services | grep -qx backend; then
  docker compose exec -T backend tar czf - -C /data . > "$CARPETA/datos.tar.gz"
fi
cp .env "$CARPETA/env.backup"
chmod 600 "$CARPETA/env.backup"

USUARIOS=$(SQL -N -B -e "SELECT COUNT(*) FROM \`$MARIADB_DATABASE\`.users" | tr -d '[:space:]')

# Una copia que no se ha probado no es una copia: se restaura en una base
# desechable y se comprueba que estan los datos
if [ "$VERIFICAR" -eq 1 ]; then
  PRUEBA="${MARIADB_DATABASE}_verify"
  SQL -e "DROP DATABASE IF EXISTS \`$PRUEBA\`; CREATE DATABASE \`$PRUEBA\`;"
  gunzip -c "$CARPETA/db.sql.gz" | sed "s/\`$MARIADB_DATABASE\`/\`$PRUEBA\`/g" | SQL
  RESTAURADOS=$(SQL -N -B -e "SELECT COUNT(*) FROM \`$PRUEBA\`.users" | tr -d '[:space:]')
  SQL -e "DROP DATABASE \`$PRUEBA\`;"
  [ "$RESTAURADOS" = "$USUARIOS" ] || fallo "la copia no restaura bien: $RESTAURADOS usuarios frente a $USUARIOS"
  log "[backup] verificada: $USUARIOS usuarios"
fi

cat > "$CARPETA/LEEME.txt" <<TXT
Copia de $PROYECTO del $(date --iso-8601=seconds) en $(hostname)
usuarios: $USUARIOS
Restaurar:  ./scripts/restaurar.sh $CARPETA
TXT

# Rotacion local: solo carpetas con nombre de fecha dentro de DESTINO
find "${DESTINO:?}" -mindepth 1 -maxdepth 1 -type d -name '20*' -printf '%T@ %p\n' \
  | sort -rn | tail -n +$((CONSERVAR + 1)) | cut -d' ' -f2- \
  | while IFS= read -r vieja; do rm -rf -- "${vieja:?}"; done

# Copia al Windows: un .tar por copia, y alli tambien se guardan CONSERVAR
if [ "$REMOTO" -eq 1 ] && [ -n "${BACKUP_REMOTO:-}" ]; then
  HOST="${BACKUP_REMOTO%%:*}"
  RUTA="${BACKUP_REMOTO#*:}"
  RUTA_WIN="${RUTA//\//\\}"
  PAQUETE="${DESTINO:?}/${SELLO:?}.tar"
  tar cf "$PAQUETE" -C "$DESTINO" "$SELLO"
  if ! ssh -o BatchMode=yes -o ConnectTimeout=15 "$HOST" "if not exist $RUTA_WIN mkdir $RUTA_WIN" >/dev/null 2>&1; then
    rm -f -- "$PAQUETE"
    fallo "el equipo de copias ($HOST) no responde"
  fi
  if ! scp -O -q -o BatchMode=yes -o ConnectTimeout=15 "$PAQUETE" "$HOST:$RUTA/"; then
    rm -f -- "$PAQUETE"
    fallo "no se pudo copiar a $BACKUP_REMOTO"
  fi
  rm -f -- "$PAQUETE"
  ssh -o BatchMode=yes "$HOST" "dir /b /o-d $RUTA_WIN\\*.tar" 2>/dev/null | tr -d '\r' | tail -n +$((CONSERVAR + 1)) \
    | while IFS= read -r f; do [ -n "$f" ] && ssh -n -o BatchMode=yes "$HOST" "del /q $RUTA_WIN\\$f" >/dev/null 2>&1 || true; done
  log "[backup] copiada a $BACKUP_REMOTO"
fi
log "[backup] hecho: $(du -sh "$CARPETA" | cut -f1)"
