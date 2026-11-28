"""La IP real del cliente detras de nginxServer y del nginx del frontend."""

from starlette.requests import Request

from app.core.net import client_ip


def peticion(xff: str | None, socket_ip: str = "172.18.0.5") -> Request:
    cabeceras = [(b"x-forwarded-for", xff.encode())] if xff else []
    return Request({"type": "http", "headers": cabeceras, "client": (socket_ip, 1234)})


def test_la_publica_mas_a_la_derecha() -> None:
    # Lo que llega en produccion: cliente, nginx de casa (privada)
    assert client_ip(peticion("83.45.12.9, 192.168.1.25")) == "83.45.12.9"


def test_no_se_fia_de_lo_que_pone_el_cliente_a_la_izquierda() -> None:
    assert client_ip(peticion("1.2.3.4, 83.45.12.9, 192.168.1.25")) == "83.45.12.9"


def test_sin_publica_la_del_socket() -> None:
    assert client_ip(peticion("192.168.1.30")) == "172.18.0.5"
    assert client_ip(peticion(None)) == "172.18.0.5"
