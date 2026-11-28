# Plantilla de apps

FastAPI + MariaDB + React, con entrar (usuario o Google), usuarios con menus,
claves de IA por usuario, copias de seguridad nocturnas, publicacion con HTTPS
en un subdominio y un esqueleto de app Android.

## Empezar una app

```sh
~/code/plantilla-app/scripts/nueva-app.sh miapp "Mi app"
```

Crea el repo privado `miapp`, lo arranca y lo deja en https://miapp.enguillem.es.
Con Claude Code: `/nueva-app miapp "Mi app" que sirve para ...`.

Requisitos en el servidor: `gh` con sesion, Docker, y `~/.config/dnstools/credenciales`
(ver `docs/publicar.md`).

## Despues

- `./scripts/dev.sh`: desarrollo con recarga.
- `./scripts/desplegar.sh`: produccion.
- Lo demas, en `CLAUDE.md` y `docs/`.
