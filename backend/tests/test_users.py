"""Gestion de usuarios (solo admin) y menus."""

from fastapi.testclient import TestClient

from tests.conftest import ADMIN_PASSWORD, USER_PASSWORD, auth_headers, login


def test_solo_el_admin(client: TestClient, normal_user) -> None:
    pepe = auth_headers(login(client, "pepe", USER_PASSWORD)["access_token"])
    assert client.get("/users", headers=pepe).status_code == 403


def test_crear_y_quitar_menus(client: TestClient, admin_user, normal_user) -> None:
    admin = auth_headers(login(client, "admin", ADMIN_PASSWORD)["access_token"])
    assert [m["clave"] for m in client.get("/users/menus", headers=admin).json()] == ["inicio", "notas"]
    r = client.post("/users", json={"username": "nuevo", "password": "Clave123456"}, headers=admin)
    assert r.status_code == 201
    assert client.post("/users", json={"username": "nuevo", "password": "Clave123456"}, headers=admin).status_code == 409

    r = client.patch(f"/users/{normal_user.id}", json={"menus": ["inicio"]}, headers=admin)
    assert r.json()["menus"] == ["inicio"]
    pepe = auth_headers(login(client, "pepe", USER_PASSWORD)["access_token"])
    # Sin el menu, el servidor tambien lo corta
    assert client.get("/notas", headers=pepe).status_code == 403
    assert client.patch(f"/users/{normal_user.id}", json={"menus": ["marte"]}, headers=admin).status_code == 400


def test_el_admin_no_se_deja_fuera(client: TestClient, admin_user) -> None:
    admin = auth_headers(login(client, "admin", ADMIN_PASSWORD)["access_token"])
    assert client.patch(f"/users/{admin_user.id}", json={"is_active": False}, headers=admin).status_code == 400
    assert client.patch(f"/users/{admin_user.id}", json={"role": "user"}, headers=admin).status_code == 400


def test_desactivar_cierra_sus_sesiones(client: TestClient, admin_user, normal_user) -> None:
    login(client, "pepe", USER_PASSWORD)
    refresh_pepe = client.cookies.get("refresh")
    admin = auth_headers(login(client, "admin", ADMIN_PASSWORD)["access_token"])
    client.patch(f"/users/{normal_user.id}", json={"is_active": False}, headers=admin)
    client.cookies.set("refresh", refresh_pepe, path="/api/auth")
    assert client.post("/auth/refresh").status_code == 401
