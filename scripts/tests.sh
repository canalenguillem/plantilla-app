#!/usr/bin/env bash
# Tests del backend contra una base MariaDB de pruebas (<bd>_test).
#   ./scripts/tests.sh               todos
#   ./scripts/tests.sh -k notas      los que coincidan
set -euo pipefail
source "$(dirname "$0")/_comun.sh"
leer_env
docker compose up -d --wait db >/dev/null
# El codigo montado: se prueba lo que hay en disco, no lo de la ultima imagen
exec docker compose run --rm --no-deps -T -v "$RAIZ/backend:/app" --entrypoint "" backend \
  pytest -q -p no:warnings -p no:cacheprovider "$@"
