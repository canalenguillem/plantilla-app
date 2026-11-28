from collections.abc import Generator

import pytest
from argon2 import PasswordHasher
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session, sessionmaker

import app.core.security as security
import app.models  # noqa: F401  (registra los modelos en Base.metadata)
from app.core.config import settings
from app.core.rate_limit import login_rate_limiter
from app.db.base import Base
from app.db.session import get_db
from app.main import app as fastapi_app
from app.models.user import User, UserRole
from app.services import user_service

settings.startup_tasks_enabled = False
# El cliente de pruebas va por http: una cookie Secure no se mandaria
settings.cookie_secure = False

# Contra una base MariaDB aparte ("<bd>_test"): el mismo motor que produccion
engine = create_engine(settings.test_database_url, pool_pre_ping=True)
TestingSessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)

# argon2 es lento a proposito; en tests basta con la misma funcion mas barata
security._hasher = PasswordHasher(time_cost=1, memory_cost=8, parallelism=1)

ADMIN_PASSWORD = "AdminPass1234"
USER_PASSWORD = "UserPass1234"


@pytest.fixture(scope="session", autouse=True)
def database_schema() -> Generator[None, None, None]:
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    yield
    Base.metadata.drop_all(engine)


@pytest.fixture(autouse=True)
def fresh_database(database_schema) -> Generator[None, None, None]:
    """Cada test empieza con las tablas vacias (vaciar es mucho mas barato que
    rehacer el esquema)."""
    with engine.begin() as conn:
        conn.execute(text("SET FOREIGN_KEY_CHECKS = 0"))
        for table in reversed(Base.metadata.sorted_tables):
            conn.execute(table.delete())
        conn.execute(text("SET FOREIGN_KEY_CHECKS = 1"))
    login_rate_limiter.clear()
    yield
    login_rate_limiter.clear()


@pytest.fixture
def db() -> Generator[Session, None, None]:
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture
def client() -> Generator[TestClient, None, None]:
    def override_get_db() -> Generator[Session, None, None]:
        session = TestingSessionLocal()
        try:
            yield session
        finally:
            session.close()

    fastapi_app.dependency_overrides[get_db] = override_get_db
    # Como el navegador: la API cuelga de /api (asi la cookie de sesion, que
    # solo se manda a /api/auth, viaja igual que en produccion)
    with TestClient(fastapi_app, base_url="http://testserver/api") as test_client:
        yield test_client
    fastapi_app.dependency_overrides.clear()


def _make_user(**kwargs) -> User:
    with TestingSessionLocal() as session:
        user = user_service.create_user(session, **kwargs)
        session.commit()
        session.refresh(user)
        session.expunge(user)
        return user


@pytest.fixture
def admin_user() -> User:
    return _make_user(username="admin", password=ADMIN_PASSWORD, email="admin@example.com", role=UserRole.admin)


@pytest.fixture
def normal_user() -> User:
    return _make_user(username="pepe", password=USER_PASSWORD, email="pepe@example.com", role=UserRole.user)


def login(client: TestClient, username: str, password: str, app: bool = False) -> dict:
    cabeceras = {"X-Cliente": "app"} if app else {}
    r = client.post("/auth/login", json={"username": username, "password": password}, headers=cabeceras)
    assert r.status_code == 200, r.text
    return r.json()


def auth_headers(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}
