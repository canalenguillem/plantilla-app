"""Los apartados del menu que se dan o se quitan a cada usuario.

Al añadir un apartado a la app: una entrada aqui (y la misma clave en
frontend/src/lib/menus.ts). "Mi cuenta" no esta: cada uno tiene que poder
cambiar su contrasena.
"""

MENUS: dict[str, str] = {
    "inicio": "Inicio",
    "notas": "Notas",
}
