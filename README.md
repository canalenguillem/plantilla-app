# Plantilla de apps

FastAPI + MariaDB + React, con entrar (usuario o Google), usuarios con menus,
claves de IA por usuario, copias de seguridad nocturnas, publicacion con HTTPS
en un subdominio y un esqueleto de app Android.

Esta guia explica como montar una app nueva desde cero y como añadirle lo suyo.
El resumen tecnico (stack, reglas, como esta hecho) esta en `CLAUDE.md`; los
detalles de publicar, puertos y Android, en `docs/`.

---

## 1. Antes de empezar (una sola vez por servidor)

Todo se hace en el servidor (75enguillem, 192.168.1.75). Hace falta:

| Que | Para que | Comprobar |
|---|---|---|
| Docker con `docker compose` | todo corre en contenedores | `docker compose version` |
| `gh` con sesion iniciada | crear el repo desde la plantilla | `gh auth status` |
| Clave SSH en GitHub | `git push` y, si `gh` no puede, clonar la plantilla | `ssh -T git@github.com` |
| `python3` | generar el `.env` | `python3 --version` |
| `~/.config/dnstools/credenciales` | publicar en internet (DNS + nginx + certificado) | ver `docs/publicar.md` |

Las credenciales de dnstools, si faltan:

```sh
mkdir -p ~/.config/dnstools
printf 'DNSTOOLS_USER=...\nDNSTOOLS_PASSWORD=...\n' > ~/.config/dnstools/credenciales
chmod 600 ~/.config/dnstools/credenciales
```

Sin ellas se puede montar igual la app con `--sin-publicar` (solo en la LAN).

---

## 2. Crear la app

```sh
~/code/plantilla-app/scripts/nueva-app.sh miapp "Mi app"
```

- `miapp`: minusculas, numeros y guiones (2-31 caracteres). Sera el nombre del
  repo, de la carpeta `~/code/miapp`, del proyecto de Docker, de la base de
  datos y el subdominio.
- `"Mi app"`: el nombre que se ve en la web y en el movil.
- Opciones: `--sin-publicar` (no toca el DNS) y `--zona otro.dominio` (por
  defecto `enguillem.es`).

Lo que hace, en orden:

1. Crea el repo privado `canalenguillem/miapp` desde la plantilla y lo clona en
   `~/code/miapp`. Si `gh` no tiene permiso para crear repos, copia la plantilla
   por SSH y al final te dice como crear el repo vacio a mano.
2. Busca un puerto libre (8100-8999) y una subred de Docker libre
   (`10.213.X.0/24`). Ver `docs/puertos.md`.
3. Escribe el `.env` (permisos 600) con contraseñas y claves al azar.
4. Pone el nombre: `package.json`, paquete Android (`es.enguillem.miapp`),
   `apiBase` del movil, primera linea de `README.md` y `CLAUDE.md`. Hace commit y push.
5. Pasa los tests, arranca en produccion (`desplegar.sh`) e instala la copia
   nocturna en el cron.
6. Publica `https://miapp.enguillem.es` (registro DNS en Cloudflare, sitio en
   nginxServer y certificado de Let's Encrypt; tarda un par de minutos).

Al terminar escribe la URL y donde esta la contraseña del admin.

### Primera entrada

- Usuario `admin`; la contraseña es `ADMIN_PASSWORD` del `.env`:
  `grep ADMIN_PASSWORD ~/code/miapp/.env`
- Cambiala en **Mi cuenta** nada mas entrar. Cambiar `ADMIN_PASSWORD` en el
  `.env` despues no hace nada: el admin solo se crea si no existe.
- Pon tambien tu correo en Mi cuenta: asi puedes entrar escribiendo el correo,
  o con Google.

### Entrar con Google (opcional)

1. En console.cloud.google.com: *APIs y servicios > Credenciales > Crear ID de
   cliente OAuth*, tipo **Aplicacion web**.
2. En *Origenes de JavaScript autorizados*: `https://miapp.enguillem.es`
   (y `http://192.168.1.75:<APP_PORT>` si quieres probarlo en la LAN).
3. Copia el ID de cliente a `GOOGLE_CLIENT_ID` en `.env` y `./scripts/desplegar.sh`.

Quien entra con Google por primera vez queda **pendiente**: lo activas tu en
*Usuarios*. No hay registro publico.

### Si algo falla a medias

`nueva-app.sh` se para con `[nueva-app] ERROR: ...`. Segun donde:

- **Repo vacio tras crearlo**: `cd ~/code/miapp && git pull` y sigue a mano
  desde el paso que falto (los pasos son los de la lista de arriba).
- **Tests**: el script enseña las ultimas lineas; arregla y
  `./scripts/desplegar.sh`.
- **Publicar**: la app ya esta en marcha en la LAN; repite solo
  `./scripts/publicar.sh miapp`.
- **Empezar de cero**: `docker compose down -v` dentro de la carpeta (borra la
  base de datos), borra `~/code/miapp` y el repo de GitHub, y vuelve a lanzarlo.

---

## 3. Trabajar en la app

```sh
cd ~/code/miapp
./scripts/dev.sh          # desarrollo: codigo montado y recarga al guardar (Ctrl+C para parar)
./scripts/tests.sh        # tests del backend (base <bd>_test, nunca la de verdad)
./scripts/tests.sh -k notas
docker compose build frontend   # comprueba el frontend (pasa tsc)
./scripts/desplegar.sh    # a produccion: tests, copia de la BD, reconstruir, esperar a /api/salud
```

`dev.sh` usa el mismo puerto que produccion: mientras desarrollas, la app
publicada es la de desarrollo. Al acabar, `./scripts/desplegar.sh` la deja otra
vez en modo produccion. No dejes `dev.sh` corriendo con la app publicada.

Logs: `docker compose logs -f backend` (o `frontend`, `db`).
API documentada: `https://miapp.enguillem.es/api/docs`.

---

## 4. Añadir un apartado

Copia el ejemplo de **Notas**: algo que pertenece a cada usuario, con su menu.
Para un apartado `tareas`:

### Backend (`backend/app/`)

1. **Modelo** `models/tarea.py`, copiando `models/nota.py`: `user_id` con
   `ForeignKey("users.id", ondelete="CASCADE")`, `is_deleted` para el borrado
   blando, `created_at`/`updated_at`. Añadelo a `models/__init__.py`.
2. **Migracion**, con `dev.sh` en marcha (el codigo esta montado, asi el fichero
   aparece en tu carpeta y no queda como root):

   ```sh
   docker compose exec -u "$(id -u):$(id -g)" backend \
     alembic revision --autogenerate -m "tareas"
   ```

   Revisa el fichero generado en `alembic/versions/`. Se aplica solo al
   arrancar. **Nunca edites una migracion ya aplicada**: haz otra.
3. **Esquemas** `schemas/tarea.py` (`TareaIn` con limites de longitud,
   `TareaOut` con `from_attributes=True`).
4. **Router** `api/routers/tareas.py`, copiando `routers/notas.py`:
   - `dependencies=[require_menu("tareas")]` en el `APIRouter`;
   - una funcion `_mia()` que da **404** si la tarea no es del usuario o esta
     borrada (nunca 403: no se dice que existe);
   - borrar = `is_deleted = True`.

   Registralo en `main.py`: `app.include_router(tareas.router)`.
5. **Menu**: `"tareas": "Tareas"` en `core/menus.py`.
6. **Tests** `tests/test_tareas.py`, copiando `tests/test_notas.py`: como
   minimo crear/editar/borrar y que lo de otro usuario da 404.

### Frontend (`frontend/src/`)

1. Tipo en `types.ts` y llamadas en `api/index.ts` (como las de Notas).
2. Pagina `pages/Tareas.tsx`, copiando `pages/Notas.tsx`. Estilos solo con las
   clases y variables de `styles.css` (sin Tailwind ni librerias de UI).
3. Ruta en `main.tsx`:
   `{ path: '/tareas', element: <ConMenu menu="tareas"><TareasPage /></ConMenu> }`
4. Menu en `lib/menus.ts`: `{ clave: 'tareas', ruta: '/tareas', nombre: 'Tareas' }`
   (misma clave que en el backend).

### Dar acceso

El admin ve todos los menus. A cada usuario se le marca el apartado en
*Usuarios*. El servidor corta igualmente lo que no tenga marcado.

### Comprobar y subir

```sh
./scripts/tests.sh && docker compose build frontend
git add -A && git commit -m "Tareas: ..." && git push
./scripts/desplegar.sh
```

Cuando sobre el ejemplo, Notas se borra igual que se añade (modelo, migracion
que quite la tabla, router, menu, pagina, tests).

---

## 5. Usar la IA

Cada usuario pone su clave (OpenAI, Anthropic o Grok) en *Mi cuenta*: la paga
el, no el servidor. Desde un router:

```python
from app.services import ai_keys, ia

conf = ai_keys.config(db, current_user)   # None si no tiene clave
if conf is None:
    raise HTTPException(400, "Pon tu clave de IA en Mi cuenta.")
respuesta = ia.preguntar(conf, "Eres un asistente...", texto, json=True)
```

Tambien acepta `imagen=...`. Las claves van cifradas con una clave sacada de
`JWT_SECRET_KEY`: si cambias ese secreto, todos tienen que volver a ponerlas.

---

## 6. Ficheros subidos

El backend tiene el volumen `/data` (servicio `backend` en
`docker-compose.yml`). Guarda ahi lo que suban los usuarios: entra en la copia
de seguridad. El limite de subida es 50 MB (`frontend/nginx.conf`); si lo
subes, sube tambien el del nginx de casa (nginxServer).

---

## 7. App Android

En `android/`, ya renombrada y apuntando a `https://miapp.enguillem.es/api`.
Se compila en Docker, sin SDK en el ordenador:

```sh
cd android
./crear-clave.sh                          # una vez; GUARDA android/keystore/ (fuera de git)
./compilar.sh "lintDebug assembleRelease"
./instalar.sh                             # al movil por depuracion inalambrica
./publicar.sh                             # deja el apk en la web (/app/app.apk); luego desplegar.sh
```

Sube `versionCode` y `versionName` en `app/build.gradle.kts` en cada version.
Mas en `docs/android.md`.

---

## 8. Copias de seguridad

- Cada noche (cron) `scripts/backup.sh` copia la BD, `/data` y el `.env` a
  `~/backups/miapp` y al Windows (`BACKUP_REMOTO`), y la verifica restaurandola
  en una base desechable (`<bd>_verify`). Se guardan las `BACKUP_KEEP` mas recientes.
- `desplegar.sh` hace una copia antes de cada despliegue.
- Restaurar (pide confirmacion y antes copia lo que hay):

  ```sh
  ./scripts/restaurar.sh ~/backups/miapp/2026-11-28_043000
  ```

---

## 9. Reglas

- Todo en **castellano**: interfaz, errores de la API, comentarios, commits.
- `docker-compose.yml` **es produccion**; el desarrollo va por `dev.sh`.
- Nunca se suben `.env`, `android/keystore/` ni `client_secret_*.json`.
- Una migracion nueva por cada cambio de modelo.
- Lo de otro usuario responde 404. Borrado blando.
- Tests antes de dar algo por hecho.
- Variable nueva en el `.env`: añadela tambien, vacia, a `.env.example`, y a
  `core/config.py`.
