#!/bin/sh
# Compila la version firmada y la deja en la web (/app/<paquete>.apk), con un
# enlace en la pagina de la app. Despues: ./scripts/desplegar.sh
set -e
cd "$(dirname "$0")"
./compilar.sh assembleRelease
mkdir -p ../frontend/public/app
cp app/build/outputs/apk/release/app-release.apk ../frontend/public/app/app.apk
echo "Publicada en frontend/public/app/app.apk"
