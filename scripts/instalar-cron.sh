#!/usr/bin/env bash
# Copia nocturna en el cron del usuario (sin repetirla si ya esta). La hora se
# reparte por proyecto para que no coincidan todas: entre las 3:00 y las 4:59.
set -euo pipefail
source "$(dirname "$0")/_comun.sh"
leer_env
PROYECTO="${COMPOSE_PROJECT_NAME:-$(basename "$RAIZ")}"
MINUTOS=$(( $(echo -n "$PROYECTO" | cksum | cut -d' ' -f1) % 120 ))
HORA=$(( 3 + MINUTOS / 60 )); MIN=$(( MINUTOS % 60 ))
LINEA="$MIN $HORA * * * cd $RAIZ && ./scripts/backup.sh --quiet >> $HOME/backups/$PROYECTO.log 2>&1"
mkdir -p "$HOME/backups"
( crontab -l 2>/dev/null | grep -vF "cd $RAIZ && ./scripts/backup.sh" ; echo "$LINEA" ) | crontab -
echo "[cron] copia diaria a las $(printf '%d:%02d' "$HORA" "$MIN")"
