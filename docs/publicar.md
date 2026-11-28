# Publicar en internet

`./scripts/publicar.sh <subdominio> [zona]` usa la API de dnstools
(https://dnstools.enguillem.es, codigo en mallorcaPool `~/bash_scripts`):

1. `POST /api/auth/login` con el usuario de dnstools.
2. `GET /api/zones` para el id de la zona (`enguillem.es` por defecto).
3. `POST /api/records {zone_id, name, target: "192.168.1.75:APP_PORT"}`: crea el
   registro A en Cloudflare (sin proxy) y, por SSH, el sitio de nginx en
   nginxServer (25enguillem, 192.168.1.25) con el certificado de Let's Encrypt
   (DNS-01). Tarda hasta un par de minutos.
4. Comprueba `https://<sub>.<zona>/api/salud`.

Para cambiar el puerto de destino despues: en la web de dnstools, o
`PUT /api/records/{id}/target`.

## Credenciales

Un usuario propio para los scripts, creado en dnstools. En el servidor:

```sh
mkdir -p ~/.config/dnstools
printf 'DNSTOOLS_USER=...\nDNSTOOLS_PASSWORD=...\n' > ~/.config/dnstools/credenciales
chmod 600 ~/.config/dnstools/credenciales
```

Nunca en el repositorio ni en el chat.

## Entrar con Google

En console.cloud.google.com, credenciales OAuth de tipo "Aplicacion web", con
`https://<sub>.<zona>` en "Origenes de JavaScript autorizados". El ID de cliente
va en `GOOGLE_CLIENT_ID` del `.env` y se reconstruye (`./scripts/desplegar.sh`).
Quien entre con Google por primera vez queda pendiente hasta que el admin lo active.
