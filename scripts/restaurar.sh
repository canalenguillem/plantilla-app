#!/usr/bin/env bash
# Restaura una copia de scripts/backup.sh: base de datos y ficheros subidos.
# Antes hace una copia de lo que hay ahora, por si acaso.
#   ./scripts/restaurar.sh ~/backups/miapp/2026-11-28_043000
set -euo pipefail
source "$(dirname "$0")/_comun.sh"
leer_env
CARPETA="${1:-}"
[ -n "$CARPETA" ] && [ -f "$CARPETA/db.sql.gz" ] || fallo "indica la carpeta de una copia (con db.sql.gz)"

read -r -p "Esto sustituye la base de datos de $COMPOSE_PROJECT_NAME por la copia de $(basename "$CARPETA"). ¿Seguir? [s/N] " r
[ "$r" = "s" ] || exit 1

./scripts/backup.sh --no-verify --sin-remoto
gunzip -c "$CARPETA/db.sql.gz" | docker compose exec -T db mariadb -u root -p"$MARIADB_ROOT_PASSWORD"
if [ -f "$CARPETA/datos.tar.gz" ]; then
  docker compose exec -T backend sh -c 'cd /data && tar xzf -' < "$CARPETA/datos.tar.gz"
fi
docker compose restart backend
echo "[restaurar] hecho"
