"""La IP real del cliente detras de los proxies."""

from __future__ import annotations

import ipaddress

from starlette.requests import Request


def client_ip(request: Request) -> str:
    """En produccion la cadena es: cliente -> nginx de casa (nginxServer) ->
    nginx del frontend -> backend, asi que la IP del socket es siempre la del
    contenedor frontend. Se toma la IP publica mas a la derecha de
    X-Forwarded-For: las que añaden nuestros proxies son privadas, y las de mas
    a la izquierda las puede inventar el cliente. Sin ninguna publica (acceso
    desde la LAN o en desarrollo), la del socket."""
    fallback = request.client.host if request.client else "desconocida"
    cabecera = request.headers.get("x-forwarded-for", "")
    for raw in reversed([p.strip() for p in cabecera.split(",") if p.strip()]):
        try:
            ip = ipaddress.ip_address(raw)
        except ValueError:
            continue
        if ip.is_global:
            return str(ip)
    return fallback
