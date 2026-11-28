# Lo que comparten los scripts: ir a la raiz y leer el .env (el entorno manda
# sobre el .env, asi se puede lanzar BACKUP_KEEP=1 ./scripts/backup.sh).
RAIZ="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$RAIZ"

fallo() { echo "[$(basename "$0" .sh)] ERROR: $*" >&2; exit 1; }

leer_env() {
  [ -f .env ] || fallo "no hay .env en $RAIZ (copia .env.example o usa scripts/nueva-app.sh)"
  while IFS= read -r linea; do
    case "$linea" in ''|'#'*) continue ;; esac
    clave="${linea%%=*}"
    [ -n "${!clave:-}" ] || export "$clave=${linea#*=}"
  done < .env
}
