from functools import lru_cache
from urllib.parse import quote_plus

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Configuracion de la aplicacion, leida del entorno (.env). Toda variable
    nueva va tambien a .env.example, vacia."""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_nombre: str = "Plantilla"

    # --- Base de datos (MariaDB) ---
    db_host: str = "db"
    db_port: int = 3306
    mariadb_database: str = "app"
    mariadb_user: str = "app"
    mariadb_password: str = ""

    # --- Sesiones ---
    # Sin valor por defecto a proposito: si falta, la app no arranca.
    jwt_secret_key: str
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 15
    refresh_token_expire_days: int = 14
    # El refresh va en una cookie httpOnly: JavaScript no la puede leer, asi
    # que un fallo XSS no roba la sesion. Secure (solo HTTPS) en produccion.
    cookie_secure: bool = True

    # --- App ---
    cors_origins: str = ""
    min_password_length: int = 10
    login_rate_limit_attempts: int = 5
    login_rate_limit_window_seconds: int = 300

    # --- Admin inicial (se crea al arrancar si no existe) ---
    admin_username: str = "admin"
    admin_email: str = ""
    admin_password: str = ""

    # --- Entrar con Google ---
    # ID de cliente OAuth (Aplicacion web) de Google Cloud. Vacio: sin boton.
    google_client_id: str = ""
    google_timeout_seconds: int = 10

    # --- Tareas al arrancar: los tests las apagan ---
    startup_tasks_enabled: bool = True

    def url_bd(self, nombre: str | None = None) -> str:
        return (
            f"mysql+pymysql://{quote_plus(self.mariadb_user)}:{quote_plus(self.mariadb_password)}"
            f"@{self.db_host}:{self.db_port}/{nombre or self.mariadb_database}?charset=utf8mb4"
        )

    @property
    def database_url(self) -> str:
        return self.url_bd()

    @property
    def test_database_url(self) -> str:
        # Los tests van contra "<bd>_test", que crea docker/mariadb/init
        return self.url_bd(f"{self.mariadb_database}_test")

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()  # type: ignore[call-arg]


settings = get_settings()
