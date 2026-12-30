from fastapi import APIRouter
from backend.app.routers import auth, devices, files, firmware, operations

api_router = APIRouter()
api_router.include_router(auth.router)
api_router.include_router(devices.router)
api_router.include_router(files.router)
api_router.include_router(firmware.router)
api_router.include_router(operations.router)
