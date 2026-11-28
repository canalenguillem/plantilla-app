from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routers import ai, auth, notas, users
from app.core.config import settings

app = FastAPI(
    title=settings.app_nombre,
    # El nginx del frontend sirve la API en /api: asi /docs y /openapi.json salen bien
    root_path="/api",
)

if settings.cors_origin_list:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

app.include_router(auth.router)
app.include_router(users.router)
app.include_router(ai.router)
app.include_router(notas.router)


@app.get("/salud", tags=["salud"])
def salud() -> dict[str, str]:
    return {"estado": "ok"}
