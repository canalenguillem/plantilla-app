#!/bin/sh
# Instala el apk firmado en el movil por depuracion inalambrica, como si
# viniera de Google Play: si no, Android Auto no la muestra. El movil tiene que
# estar emparejado (adb pair) con el contenedor djwill-adb (el mismo para todas
# las apps: se emparejo una vez desde djWill) y en la misma wifi.
set -e
cd "$(dirname "$0")"
APK=app/build/outputs/apk/release/app-release.apk
PAQUETE=$(grep -oE 'applicationId = "[^"]+"' app/build.gradle.kts | cut -d'"' -f2)
docker start djwill-adb >/dev/null 2>&1 || true
# El puerto cambia cada vez que se activa la depuracion: se busca por mDNS
DESTINO=$(docker exec djwill-adb adb mdns services 2>/dev/null | awk '/_adb-tls-connect/ {print $3; exit}')
if [ -n "$DESTINO" ]; then docker exec djwill-adb adb connect "$DESTINO" >/dev/null 2>&1 || true; fi
MOVIL=$(docker exec djwill-adb adb devices | awk 'NR>1 && $2=="device" && $1 ~ /:/ {print $1; exit}')
if [ -z "$MOVIL" ]; then
  echo "No veo el movil: activa la Depuracion inalambrica y que este en la wifi de casa." >&2
  exit 1
fi
docker cp "$APK" djwill-adb:/tmp/app.apk
docker exec djwill-adb adb -s "$MOVIL" install -r -i com.android.vending /tmp/app.apk
docker exec djwill-adb adb -s "$MOVIL" shell dumpsys package "$PAQUETE" | grep -m1 versionName
