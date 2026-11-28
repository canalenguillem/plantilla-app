from pydantic import BaseModel, Field


class LoginRequest(BaseModel):
    # Usuario o correo, por eso admite la longitud de un correo
    username: str = Field(min_length=1, max_length=255)
    password: str = Field(min_length=1, max_length=128)


class GoogleLoginRequest(BaseModel):
    # El ID token que devuelve el boton de Google
    credential: str = Field(min_length=1, max_length=4096)


class AuthConfig(BaseModel):
    app_nombre: str
    google_client_id: str | None


class RefreshRequest(BaseModel):
    # Solo las apps (Android): el navegador lo manda en la cookie
    refresh_token: str | None = Field(default=None, max_length=200)


class Sesion(BaseModel):
    """Lo que devuelve entrar o renovar. El refresh token va en una cookie
    httpOnly; solo se incluye aqui para las apps (cabecera X-Cliente: app)."""

    access_token: str
    token_type: str = "bearer"
    expires_in: int
    refresh_token: str | None = None
