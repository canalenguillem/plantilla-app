#!/usr/bin/env bash
# Pone en produccion lo que hay en disco: tests, copia de la base de datos,
# reconstruir y comprobar que responde. Las migraciones se aplican al arrancar.
#   ./scripts/desplegar.sh
#   ./scripts/desplegar.sh --sin-tests
set -euo pipefail
source "$(dirname "$0")/_comun.sh"
leer_env

if [ "${1:-}" != "--sin-tests" ]; then
  echo "[desplegar] tests..."
  ./scripts/tests.sh || fallo "los tests fallan: no se despliega"
fi

if docker compose ps --status running --services 2>/dev/null | grep -qx backend; then
  echo "[desplegar] copia de seguridad antes de tocar nada..."
  ./scripts/backup.sh --no-verify --quiet --sin-remoto || fallo "la copia ha fallado: no se despliega"
fi

echo "[desplegar] reconstruyendo y arrancando..."
docker compose up -d --build

echo "[desplegar] esperando a que responda en el puerto $APP_PORT..."
for _ in $(seq 1 60); do
  if curl -fsS "http://127.0.0.1:$APP_PORT/api/salud" >/dev/null 2>&1; then
    echo "[desplegar] en marcha: http://127.0.0.1:$APP_PORT"
    exit 0
  fi
  sleep 2
done
docker compose logs --tail 40 backend >&2
fallo "no responde en /api/salud"
