# CLAUDE.md

Esta es la plantilla de apps de enguillem (canalenguillem/plantilla-app).
Con esto no hace falta explorar el repo para saber como esta hecho.

## Stack
- **backend/**: FastAPI 0.115 + SQLAlchemy 2 **sincrono** (PyMySQL) + Alembic +
  MariaDB 11.4. Python 3.12. Las migraciones se aplican solas al arrancar
  (`docker-entrypoint.sh`); el admin inicial sale del `.env` (`app/cli/seed.py`).
- **frontend/**: React 19 + Vite + TypeScript, **CSS propio** (`src/styles.css`,
  variables de color, tema claro/oscuro automatico). Sin Tailwind ni librerias de UI.
- **android/**: Kotlin + Compose, contra la misma API. Se compila en Docker.
- Un solo puerto publicado (`APP_PORT`): el nginx del frontend sirve la web y
  pasa `/api` al backend. En internet, nginxServer (25enguillem) hace de proxy
  con HTTPS (`scripts/publicar.sh` via dnstools).

## Reglas
- Todo en **castellano**: textos de la interfaz, mensajes de error de la API,
  comentarios y commits.
- `docker-compose.yml` **es produccion**. `scripts/dev.sh` añade
  `docker-compose.dev.yml` (codigo montado y recarga).
- Tests antes de dar algo por hecho: `./scripts/tests.sh` (base `<bd>_test`,
  nunca la de verdad). El frontend se comprueba con `docker compose build frontend`
  (pasa `tsc`).
- Desplegar: `./scripts/desplegar.sh` (tests, copia de la BD, `up -d --build`,
  espera a `/api/salud`).
- Nunca se sube `.env`, `android/keystore/` ni `client_secret_*.json`.
- Migracion nueva por cada cambio de modelo (`alembic revision -m ...` dentro del
  contenedor); nunca se edita una ya aplicada.
- No hay registro publico: los usuarios los crea el admin, o entran con Google
  y quedan pendientes hasta que el admin los activa.
- Lo de otro usuario responde **404**, no 403. Borrado blando (`deleted_at`).

## Como esta hecho
- **Sesion**: acceso JWT de 15 min en memoria (web) + renovacion de 14 dias en
  cookie httpOnly `refresh` (path `/api/auth`), rotatoria con deteccion de
  reutilizacion (si se reutiliza una, se cierran todas). La app Android manda
  `X-Cliente: app` y recibe la renovacion en el cuerpo. `frontend/src/api/client.ts`
  renueva solo ante un 401 (una sola vez aunque fallen varias a la vez).
- **Usuarios y menus**: `role` admin/user; cada user ve los menus de
  `user.menus` (claves de `app/core/menus.py`, el admin todos). Para un apartado
  nuevo: clave en `menus.py` y en `frontend/src/lib/menus.ts`, y
  `Depends(require_menu("clave"))` en su router.
- **IP del cliente**: `app/core/net.py` (la publica mas a la derecha de
  X-Forwarded-For). Limite de intentos de entrar en `app/core/rate_limit.py`.
- **Claves de IA por usuario**: OpenAI, Anthropic y Grok, cifradas (Fernet con
  clave derivada de `JWT_SECRET_KEY`), en Mi cuenta. Para usarlas:
  `conf = ai_keys.config(db, user)` y `ia.preguntar(conf, sistema, texto, imagen=..., json=True)`.
- **Ejemplo a copiar**: Notas (`models/nota.py`, `schemas/nota.py`,
  `routers/notas.py`, `tests/test_notas.py`, `pages/Notas.tsx`, la pantalla de
  Android). Algo nuevo de cada usuario se hace igual.

## Operacion
| Script | Que hace |
|---|---|
| `scripts/nueva-app.sh <nombre> ["Nombre"]` | repo nuevo desde la plantilla, puerto y subred libres, `.env`, arranque, cron y publicacion |
| `scripts/dev.sh` | desarrollo con recarga |
| `scripts/tests.sh [-k x]` | tests del backend |
| `scripts/desplegar.sh` | poner en produccion |
| `scripts/backup.sh` | copia (BD + /data + .env), verificada restaurandola, a `~/backups/<app>` y al Windows (`BACKUP_REMOTO`) |
| `scripts/restaurar.sh <carpeta>` | restaurar una copia |
| `scripts/instalar-cron.sh` | copia nocturna |
| `scripts/publicar.sh <sub> [zona]` | DNS en Cloudflare + nginx + certificado con dnstools |
| `android/compilar.sh [tarea]`, `instalar.sh`, `publicar.sh`, `crear-clave.sh`, `renombrar.sh` | app Android |

Mas detalle en `docs/`. Servidor: 75enguillem (192.168.1.75). Docker ha agotado
los rangos de red automaticos: cada app lleva su subred fija `APP_SUBNET`.
