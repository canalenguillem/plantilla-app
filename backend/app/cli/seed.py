"""Crea el admin inicial con ADMIN_USERNAME / ADMIN_PASSWORD del .env si
todavia no existe. Lo lanza el entrypoint en cada arranque (no hace nada si
ya esta). No hay registro publico: los demas los crea el admin o entran con
Google y el admin los aprueba."""

from app.core.config import settings
from app.db.session import SessionLocal
from app.models.user import UserRole
from app.services import user_service


def main() -> None:
    if not settings.admin_password:
        print("[seed] ADMIN_PASSWORD vacio: no se crea el admin.")
        return
    with SessionLocal() as db:
        if user_service.get_by_username(db, settings.admin_username):
            return
        user_service.create_user(
            db,
            username=settings.admin_username,
            password=settings.admin_password,
            email=settings.admin_email or None,
            role=UserRole.admin,
        )
        db.commit()
        print(f"[seed] Admin '{settings.admin_username}' creado.")


if __name__ == "__main__":
    main()
