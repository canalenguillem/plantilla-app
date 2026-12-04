"""Entrar, renovar la sesion y salir.

La sesion son dos tokens: uno de acceso que dura 15 minutos y vive en la
memoria de la pagina, y uno de renovacion que va en una cookie httpOnly (el
JavaScript de la pagina no la puede leer, asi que un fallo XSS no roba la
sesion). La cookie solo se manda a /api/auth, con SameSite=Lax.

Las apps (Android) no tienen cookies de navegador: si mandan la cabecera
X-Cliente: app, el token de renovacion va tambien en la respuesta, y lo
devuelven en el cuerpo de /refresh y /logout.
"""

from datetime import timedelta

from fastapi import APIRouter, Cookie, HTTPException, Request, Response, status
from sqlalchemy.exc import IntegrityError

from app.api.deps import CurrentUser, DbSession
from app.core.config import settings
from app.core.net import client_ip
from app.core.rate_limit import login_rate_limiter
from app.core.security import create_access_token, verify_password
from app.core.time import utcnow
from app.schemas.auth import AuthConfig, GoogleLoginRequest, LoginRequest, RefreshRequest, Sesion
from app.schemas.user import EmailUpdate, PasswordChange, UserOut
from app.services import google_auth, user_service
from app.services.user_service import PasswordPolicyError

router = APIRouter(prefix="/auth", tags=["auth"])

COOKIE = "refresh"
# El navegador ve la API en /api/...: la cookie solo viaja a lo de sesion
COOKIE_PATH = "/api/auth"
# Un token rotado hace menos de esto no cuenta como robo: varias pestanas que
# se abren a la vez mandan la misma cookie, y solo la primera la rota
GRACIA_REUSO = timedelta(seconds=10)

INVALID_CREDENTIALS = HTTPException(
    status_code=status.HTTP_401_UNAUTHORIZED, detail="Usuario o contraseña incorrectos."
)


def _es_app(request: Request) -> bool:
    return request.headers.get("x-cliente", "").lower() == "app"


def _abrir_sesion(db, user, request: Request, response: Response) -> Sesion:
    access_token, expires_in = create_access_token(user.id, user.role.value)
    refresh = user_service.issue_refresh_token(db, user)
    response.set_cookie(
        COOKIE,
        refresh,
        max_age=settings.refresh_token_expire_days * 86400,
        path=COOKIE_PATH,
        httponly=True,
        secure=settings.cookie_secure,
        samesite="lax",
    )
    return Sesion(
        access_token=access_token,
        expires_in=expires_in,
        refresh_token=refresh if _es_app(request) else None,
    )


def _check_rate_limit(ip: str) -> None:
    retry_after = login_rate_limiter.retry_after(ip)
    if retry_after is not None:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Demasiados intentos fallidos. Prueba de nuevo más tarde.",
            headers={"Retry-After": str(retry_after)},
        )


@router.get("/config", response_model=AuthConfig)
def auth_config() -> AuthConfig:
    # El ID de cliente de Google es publico: va en la pagina de entrar igualmente
    return AuthConfig(app_nombre=settings.app_nombre, google_client_id=settings.google_client_id or None)


@router.post("/login", response_model=Sesion)
def login(payload: LoginRequest, request: Request, response: Response, db: DbSession) -> Sesion:
    ip = client_ip(request)
    _check_rate_limit(ip)
    user = user_service.authenticate(db, payload.username, payload.password)
    if user is None:
        login_rate_limiter.register_failure(ip)
        raise INVALID_CREDENTIALS
    login_rate_limiter.reset(ip)
    user.last_login_at = utcnow()
    sesion = _abrir_sesion(db, user, request, response)
    db.commit()
    return sesion


@router.post("/google", response_model=Sesion)
def login_google(payload: GoogleLoginRequest, request: Request, response: Response, db: DbSession) -> Sesion:
    """Entrar con Google. Quien entra por primera vez queda pendiente hasta
    que un admin lo aprueba: cuenta de Google tiene cualquiera."""
    ip = client_ip(request)
    _check_rate_limit(ip)
    try:
        email = google_auth.verify_id_token(payload.credential)
    except google_auth.GoogleAuthError as exc:
        login_rate_limiter.register_failure(ip)
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=str(exc)) from exc
    user = user_service.get_by_email(db, email)
    if user is None:
        user = user_service.create_pending_from_google(db, email)
        db.commit()
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Tu cuenta está pendiente de aprobación. Pide al administrador que te dé acceso.",
        )
    login_rate_limiter.reset(ip)
    user.last_login_at = utcnow()
    sesion = _abrir_sesion(db, user, request, response)
    db.commit()
    return sesion


def _cerrar(response: Response) -> None:
    response.delete_cookie(COOKIE, path=COOKIE_PATH)


@router.post("/refresh", response_model=Sesion)
def refresh(
    request: Request,
    response: Response,
    db: DbSession,
    payload: RefreshRequest | None = None,
    refresh: str | None = Cookie(default=None),
) -> Sesion:
    crudo = refresh or (payload.refresh_token if payload else None)
    token = user_service.get_refresh_token(db, crudo) if crudo else None
    if token is None:
        _cerrar(response)
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Sesión no válida.")
    if not token.is_usable():
        if token.revoked_at is not None and utcnow() - token.revoked_at < GRACIA_REUSO:
            # Carrera entre pestanas: esta pierde, pero no se cierra nada. Sin
            # borrar la cookie, que el navegador ya tiene la nueva
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Sesión no válida.")
        # Reutilizar un token ya rotado huele a robo: se cierran todas sus sesiones
        user_service.revoke_all_refresh_tokens(db, token.user)
        db.commit()
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Sesión caducada. Vuelve a entrar.")
    user = token.user
    if not user.is_active:
        user_service.revoke_all_refresh_tokens(db, user)
        db.commit()
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Usuario desactivado.")
    user_service.revoke_refresh_token(token)
    sesion = _abrir_sesion(db, user, request, response)
    db.commit()
    return sesion


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(
    db: DbSession,
    payload: RefreshRequest | None = None,
    refresh: str | None = Cookie(default=None),
) -> Response:
    crudo = refresh or (payload.refresh_token if payload else None)
    token = user_service.get_refresh_token(db, crudo) if crudo else None
    if token is not None:
        user_service.revoke_refresh_token(token)
        db.commit()
    # Siempre 204: salir nunca debe fallar en el cliente
    respuesta = Response(status_code=status.HTTP_204_NO_CONTENT)
    _cerrar(respuesta)
    return respuesta


@router.get("/me", response_model=UserOut)
def read_me(current_user: CurrentUser) -> UserOut:
    return UserOut.model_validate(current_user)


@router.patch("/me/password", response_model=Sesion)
def change_my_password(
    payload: PasswordChange, request: Request, response: Response, current_user: CurrentUser, db: DbSession
) -> Sesion:
    if not verify_password(payload.current_password, current_user.password_hash):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="La contraseña actual no es correcta.")
    if payload.new_password == payload.current_password:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="La nueva contraseña debe ser distinta de la actual.")
    try:
        user_service.change_password(db, current_user, payload.new_password)
    except PasswordPolicyError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    # Cambiarla cierra las demas sesiones; esta sigue con una nueva
    sesion = _abrir_sesion(db, current_user, request, response)
    db.commit()
    return sesion


@router.patch("/me/email", response_model=UserOut)
def update_my_email(payload: EmailUpdate, current_user: CurrentUser, db: DbSession) -> UserOut:
    current_user.email = payload.email or None
    current_user.updated_at = utcnow()
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Ese correo ya lo usa otro usuario.") from exc
    db.refresh(current_user)
    return UserOut.model_validate(current_user)
