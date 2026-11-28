#!/bin/sh
# Cambia el paquete y el nombre de la app: ./renombrar.sh es.enguillem.miapp "Mi app"
set -e
cd "$(dirname "$0")"
NUEVO="$1"; NOMBRE="$2"
[ -n "$NUEVO" ] && [ -n "$NOMBRE" ] || { echo "uso: ./renombrar.sh es.enguillem.miapp \"Mi app\"" >&2; exit 1; }
VIEJO=$(grep -oE 'applicationId = "[^"]+"' app/build.gradle.kts | cut -d'"' -f2)
[ "$VIEJO" = "$NUEVO" ] && exit 0
DIR_VIEJO="app/src/main/java/$(echo "$VIEJO" | tr . /)"
DIR_NUEVO="app/src/main/java/$(echo "$NUEVO" | tr . /)"
mkdir -p "$(dirname "$DIR_NUEVO")"
mv "$DIR_VIEJO" "$DIR_NUEVO"
grep -rl "$VIEJO" app instalar.sh | xargs sed -i "s/$VIEJO/$NUEVO/g"
sed -i "s|<string name=\"app_name\">[^<]*</string>|<string name=\"app_name\">$NOMBRE</string>|" app/src/main/res/values/strings.xml
sed -i "s/rootProject.name = \"[^\"]*\"/rootProject.name = \"$NOMBRE\"/" settings.gradle.kts
echo "Paquete: $NUEVO, nombre: $NOMBRE"
