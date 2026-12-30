from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from backend.app.auth.security import get_current_user
from backend.app.database import get_db
from backend.app.models.device import Chipset
from backend.app.services.device_detect import scan_usb

router = APIRouter(prefix="/devices")


@router.get("/chipsets")
def list_chipsets(
    db: Session = Depends(get_db),
    _user=Depends(get_current_user),
):
    rows = db.query(Chipset).order_by(Chipset.family, Chipset.name).all()
    return [
        {
            "id": row.id,
            "name": row.name,
            "family": row.family,
            "vendor": row.vendor,
            "supports_brom": row.supports_brom,
            "supports_preloader": row.supports_preloader,
            "supports_edl": row.supports_edl,
            "supports_fdl": row.supports_fdl,
            "requires_auth": row.requires_auth,
            "protocol_version": row.protocol_version,
        }
        for row in rows
    ]


@router.get("/scan")
def scan():
    return [
        {"vid": hex(d.vid), "pid": hex(d.pid),
         "family": d.family, "mode": d.mode, "port": d.port_path}
        for d in scan_usb()
    ]
