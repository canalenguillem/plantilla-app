# App Android

En `android/`, Kotlin + Compose contra la misma API (`apiBase` en
`gradle.properties`, que `nueva-app.sh` pone al dominio de la app). Todo se
compila en Docker (`ghcr.io/cirruslabs/android-sdk:35`, cache en el volumen
`djwill-gradle`), sin SDK en el ordenador.

1. `./crear-clave.sh` una vez: la clave de firma en `android/keystore/` (fuera de
   git). Guardala: sin ella no se pueden instalar actualizaciones encima.
2. `./compilar.sh "lintDebug assembleRelease"`.
3. `./instalar.sh`: al movil por depuracion inalambrica (contenedor `djwill-adb`,
   ya emparejado), como si viniera de Google Play: si no, Android Auto no la
   muestra. Activa "Depuracion inalambrica" y estate en la wifi de casa.
4. `./publicar.sh`: deja el apk en `frontend/public/app/app.apk` para bajarlo
   desde la web (despues `./scripts/desplegar.sh`).

Sesion: la app manda `X-Cliente: app` y guarda el token de renovacion en el
movil; `api/Api.kt` renueva solo ante un 401. Para Android Auto, mira como lo
hace djWill (`MediaLibraryService`).

Sube `versionCode` y `versionName` en `app/build.gradle.kts` en cada version.
