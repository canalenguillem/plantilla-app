"""Entrar con Google: la primera vez queda pendiente hasta que el admin aprueba."""

from fastapi.testclient import TestClient

from app.services import google_auth
from tests.conftest import ADMIN_PASSWORD, auth_headers, login


def test_cuenta_nueva_pendiente_hasta_aprobar(client: TestClient, admin_user, monkeypatch) -> None:
    monkeypatch.setattr(google_auth, "verify_id_token", lambda credential: "nueva@gmail.com")
    r = client.post("/auth/google", json={"credential": "x"})
    assert r.status_code == 403 and "pendiente" in r.json()["detail"]

    admin = auth_headers(login(client, "admin", ADMIN_PASSWORD)["access_token"])
    pendiente = next(u for u in client.get("/users", headers=admin).json() if u["email"] == "nueva@gmail.com")
    assert pendiente["is_active"] is False
    client.patch(f"/users/{pendiente['id']}", json={"is_active": True}, headers=admin)

    r = client.post("/auth/google", json={"credential": "x"})
    assert r.status_code == 200 and "refresh=" in r.headers["set-cookie"]


def test_token_de_google_malo(client: TestClient, monkeypatch) -> None:
    def falla(credential):
        raise google_auth.GoogleAuthError("La respuesta de Google no es valida.")

    monkeypatch.setattr(google_auth, "verify_id_token", falla)
    assert client.post("/auth/google", json={"credential": "x"}).status_code == 401
