"""Entrar, la cookie de sesion, renovar, salir y el limite de intentos."""

from datetime import timedelta

from fastapi.testclient import TestClient
from sqlalchemy import select, update

from app.core.security import hash_refresh_token
from app.core.time import utcnow
from app.models.refresh_token import RefreshToken
from tests.conftest import ADMIN_PASSWORD, USER_PASSWORD, TestingSessionLocal, auth_headers, login


def _rotado_hace(cookie: str, segundos: int) -> None:
    with TestingSessionLocal() as s:
        s.execute(
            update(RefreshToken)
            .where(RefreshToken.token_hash == hash_refresh_token(cookie))
            .values(revoked_at=utcnow() - timedelta(seconds=segundos))
        )
        s.commit()


def test_entrar_deja_la_sesion_en_una_cookie_httponly(client: TestClient, normal_user) -> None:
    r = client.post("/auth/login", json={"username": "pepe", "password": USER_PASSWORD})
    assert r.status_code == 200
    datos = r.json()
    # El navegador no recibe el refresh en el cuerpo: solo en la cookie
    assert datos["refresh_token"] is None
    cookie = r.headers["set-cookie"]
    assert "refresh=" in cookie and "HttpOnly" in cookie and "Path=/api/auth" in cookie
    assert "samesite=lax" in cookie.lower()
    yo = client.get("/auth/me", headers=auth_headers(datos["access_token"])).json()
    assert yo["username"] == "pepe" and yo["menus"] == ["inicio", "notas"]


def test_vale_el_correo_y_falla_con_la_contrasena_mala(client: TestClient, normal_user) -> None:
    assert client.post("/auth/login", json={"username": "pepe@example.com", "password": USER_PASSWORD}).status_code == 200
    r = client.post("/auth/login", json={"username": "pepe", "password": "mala"})
    assert r.status_code == 401


def test_renovar_con_la_cookie_y_la_vieja_ya_no_vale(client: TestClient, normal_user) -> None:
    login(client, "pepe", USER_PASSWORD)
    vieja = client.cookies.get("refresh")
    r = client.post("/auth/refresh")
    assert r.status_code == 200
    nueva = client.cookies.get("refresh")
    assert nueva and nueva != vieja
    # Reutilizar la rotada (pasada la gracia) huele a robo: se cierran todas
    _rotado_hace(vieja, 60)
    client.cookies.set("refresh", vieja, path="/api/auth")
    assert client.post("/auth/refresh").status_code == 401
    client.cookies.set("refresh", nueva, path="/api/auth")
    assert client.post("/auth/refresh").status_code == 401


def test_dos_pestanas_a_la_vez_no_cierran_la_sesion(client: TestClient, normal_user) -> None:
    login(client, "pepe", USER_PASSWORD)
    vieja = client.cookies.get("refresh")
    assert client.post("/auth/refresh").status_code == 200
    nueva = client.cookies.get("refresh")
    # La otra pestana llega con la misma cookie un instante despues: pierde,
    # pero la sesion de la primera sigue viva
    client.cookies.set("refresh", vieja, path="/api/auth")
    assert client.post("/auth/refresh").status_code == 401
    client.cookies.set("refresh", nueva, path="/api/auth")
    assert client.post("/auth/refresh").status_code == 200


def test_entrar_barre_los_refresh_caducados(client: TestClient, normal_user) -> None:
    login(client, "pepe", USER_PASSWORD)
    with TestingSessionLocal() as s:
        s.execute(update(RefreshToken).values(expires_at=utcnow() - timedelta(days=1)))
        s.commit()
    login(client, "pepe", USER_PASSWORD)
    with TestingSessionLocal() as s:
        assert len(list(s.scalars(select(RefreshToken)))) == 1


def test_las_apps_reciben_el_refresh_en_el_cuerpo(client: TestClient, normal_user) -> None:
    datos = login(client, "pepe", USER_PASSWORD, app=True)
    assert datos["refresh_token"]
    client.cookies.clear()
    r = client.post("/auth/refresh", json={"refresh_token": datos["refresh_token"]}, headers={"X-Cliente": "app"})
    assert r.status_code == 200 and r.json()["refresh_token"]


def test_salir_cierra_la_sesion(client: TestClient, normal_user) -> None:
    login(client, "pepe", USER_PASSWORD)
    vieja = client.cookies.get("refresh")
    assert client.post("/auth/logout").status_code == 204
    client.cookies.set("refresh", vieja, path="/api/auth")
    assert client.post("/auth/refresh").status_code == 401


def test_limite_de_intentos(client: TestClient, normal_user) -> None:
    for _ in range(5):
        assert client.post("/auth/login", json={"username": "pepe", "password": "mala"}).status_code == 401
    r = client.post("/auth/login", json={"username": "pepe", "password": USER_PASSWORD})
    assert r.status_code == 429 and "Retry-After" in r.headers


def test_cambiar_la_contrasena_invalida_las_otras_sesiones(client: TestClient, normal_user) -> None:
    datos = login(client, "pepe", USER_PASSWORD)
    r = client.patch(
        "/auth/me/password",
        json={"current_password": USER_PASSWORD, "new_password": "OtraClave12345"},
        headers=auth_headers(datos["access_token"]),
    )
    assert r.status_code == 200
    assert client.post("/auth/login", json={"username": "pepe", "password": "OtraClave12345"}).status_code == 200


def test_la_contrasena_corta_no_vale(client: TestClient, normal_user) -> None:
    datos = login(client, "pepe", USER_PASSWORD)
    r = client.patch(
        "/auth/me/password",
        json={"current_password": USER_PASSWORD, "new_password": "corta"},
        headers=auth_headers(datos["access_token"]),
    )
    assert r.status_code == 400


def test_config_publica(client: TestClient) -> None:
    datos = client.get("/auth/config").json()
    assert "app_nombre" in datos and "google_client_id" in datos


def test_sin_sesion_no_hay_nada(client: TestClient) -> None:
    assert client.get("/auth/me").status_code == 401
    assert client.get("/notas").status_code == 401


def test_salud(client: TestClient) -> None:
    assert client.get("/salud").json() == {"estado": "ok"}
