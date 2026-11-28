import enum
from datetime import datetime

from sqlalchemy import JSON, Boolean, DateTime, Enum, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.menus import MENUS
from app.core.time import utcnow
from app.db.base import Base


class UserRole(str, enum.Enum):
    admin = "admin"
    user = "user"


class User(Base):
    __tablename__ = "users"
    __table_args__ = ({"mysql_engine": "InnoDB"},)

    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)
    email: Mapped[str | None] = mapped_column(String(255), unique=True, nullable=True)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[UserRole] = mapped_column(
        Enum(UserRole, name="user_role", values_callable=lambda e: [m.value for m in e]),
        nullable=False,
        default=UserRole.user,
    )
    # Desactivado = no puede entrar. Las cuentas nuevas de Google empiezan asi
    # hasta que un admin las aprueba
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    # Claves de MENUS que puede ver; None es todos
    menus: Mapped[list[str] | None] = mapped_column(JSON, nullable=True)
    # Proveedor de IA elegido ("openai", "anthropic", "grok"), con su clave en ai_keys
    ai_provider: Mapped[str | None] = mapped_column(String(20), nullable=True)
    # Cualquier access token emitido antes de esta fecha deja de valer
    password_changed_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=utcnow)
    last_login_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=utcnow, onupdate=utcnow)

    refresh_tokens: Mapped[list["RefreshToken"]] = relationship(  # noqa: F821
        back_populates="user", cascade="all, delete-orphan"
    )

    @property
    def is_admin(self) -> bool:
        return self.role == UserRole.admin

    def can_use(self, menu: str) -> bool:
        # El admin lo ve todo: si no, podria quitarse a si mismo el acceso
        return self.is_admin or self.menus is None or menu in self.menus

    @property
    def visible_menus(self) -> list[str]:
        return [m for m in MENUS if self.can_use(m)]

    def __repr__(self) -> str:  # pragma: no cover
        return f"<User {self.id} {self.username} {self.role.value}>"
