#!/usr/bin/env bash
# Desarrollo: codigo montado y recarga al guardar, en el mismo puerto.
#   ./scripts/dev.sh        (Ctrl+C para parar)
#   ./scripts/dev.sh -d     en segundo plano
set -euo pipefail
source "$(dirname "$0")/_comun.sh"
leer_env
exec docker compose -f docker-compose.yml -f docker-compose.dev.yml up --build "$@"
