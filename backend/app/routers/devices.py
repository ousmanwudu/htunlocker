from fastapi import APIRouter
from backend.app.services.device_detect import scan_usb

router = APIRouter(prefix="/devices")


@router.get("/scan")
def scan():
    return [
        {"vid": hex(d.vid), "pid": hex(d.pid),
         "family": d.family, "mode": d.mode, "port": d.port_path}
        for d in scan_usb()
    ]