#!/bin/sh
# Crea la clave de firma de la app (una vez). Queda en android/keystore/, fuera
# de git: guardala con las copias de seguridad. Sin ella no se pueden publicar
# actualizaciones que se instalen encima de la app que ya tiene la gente.
set -e
cd "$(dirname "$0")"
mkdir -p keystore
if [ -f keystore/app.jks ]; then echo "Ya existe keystore/app.jks"; exit 0; fi
CLAVE=$(head -c 32 /dev/urandom | base64 | tr -dc 'A-Za-z0-9' | head -c 24)
docker run --rm -u "$(id -u):$(id -g)" -v "$PWD/keystore":/k ghcr.io/cirruslabs/android-sdk:35 \
  keytool -genkeypair -keystore /k/app.jks -alias app -keyalg RSA -keysize 4096 -validity 36500 \
  -storepass "$CLAVE" -keypass "$CLAVE" -dname "CN=$(basename "$(cd .. && pwd)"), O=enguillem, C=ES" >/dev/null 2>&1
printf 'storeFile=app.jks\nstorePassword=%s\nkeyAlias=app\nkeyPassword=%s\n' "$CLAVE" "$CLAVE" > keystore/firma.properties
chmod 600 keystore/*
echo "Clave creada en android/keystore/ (no se sube a git)"
