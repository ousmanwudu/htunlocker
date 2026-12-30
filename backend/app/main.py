"""FastAPI application entrypoint."""

from fastapi import FastAPI

from backend.app.config import settings
from backend.app.routers import (
    auth as auth_router,
    devices as devices_router,
    files as files_router,
    firmware as firmware_router,
    operations as operations_router,
)
from backend.app.ws import router as ws_router

app = FastAPI(title=settings.APP_NAME)

for router in (
    auth_router.router,
    firmware_router.router,
    operations_router.router,
    devices_router.router,
    files_router.router,
):
    app.include_router(router, prefix="/api/v1")

app.include_router(ws_router, prefix="/api/v1")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
