"""El ejemplo: cada uno ve y toca solo lo suyo."""

from fastapi.testclient import TestClient

from app.models.nota import Nota
from tests.conftest import ADMIN_PASSWORD, USER_PASSWORD, TestingSessionLocal, auth_headers, login


def test_crear_editar_borrar(client: TestClient, normal_user) -> None:
    h = auth_headers(login(client, "pepe", USER_PASSWORD)["access_token"])
    nota = client.post("/notas", json={"titulo": " Compra ", "texto": "pan"}, headers=h).json()
    assert nota["titulo"] == "Compra"
    client.put(f"/notas/{nota['id']}", json={"titulo": "Compra", "texto": "pan y leche"}, headers=h)
    assert client.get("/notas", headers=h).json()[0]["texto"] == "pan y leche"
    assert client.delete(f"/notas/{nota['id']}", headers=h).status_code == 204
    assert client.get("/notas", headers=h).json() == []
    # Borrado logico: sigue en la base de datos
    with TestingSessionLocal() as db:
        assert db.get(Nota, nota["id"]).is_deleted is True


def test_lo_de_otro_no_existe(client: TestClient, admin_user, normal_user) -> None:
    pepe = auth_headers(login(client, "pepe", USER_PASSWORD)["access_token"])
    nota = client.post("/notas", json={"titulo": "Secreto"}, headers=pepe).json()
    admin = auth_headers(login(client, "admin", ADMIN_PASSWORD)["access_token"])
    assert client.get("/notas", headers=admin).json() == []
    # 404 y no 403: ni siquiera se dice que existe
    assert client.put(f"/notas/{nota['id']}", json={"titulo": "x"}, headers=admin).status_code == 404
    assert client.delete(f"/notas/{nota['id']}", headers=admin).status_code == 404
