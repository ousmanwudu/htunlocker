from fastapi import APIRouter, Depends, UploadFile, File, HTTPException
from sqlalchemy.orm import Session
from backend.app.database import get_db
from backend.app.models import FileObject
from backend.app.services.ingest import ingest_file
from backend.app.services.s3_client import generate_presigned_url
from backend.app.deps import get_current_user
from backend.app.models.operation import User

router = APIRouter(prefix="/files")


@router.post("/upload")
async def upload_file(
    file: UploadFile = File(...),
    kind: str = "image",
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    row = ingest_file(db, file, kind, tenant_id=user.tenant_id)
    return {
        "id": str(row.id),
        "bucket": row.bucket,
        "object_key": row.object_key,
        "filename": row.filename,
        "kind": row.kind,
        "size_bytes": row.size_bytes,
        "sha256": row.sha256,
        "download_url": generate_presigned_url(row.object_key, row.bucket),
    }


@router.get("/{file_id}")
def get_file(file_id: str, db: Session = Depends(get_db),
             user: User = Depends(get_current_user)):
    row = db.query(FileObject).filter_by(
        id=file_id, tenant_id=user.tenant_id
    ).first()
    if not row:
        raise HTTPException(404, "file not found")
    return {
        "id": str(row.id),
        "filename": row.filename,
        "kind": row.kind,
        "size_bytes": row.size_bytes,
        "sha256": row.sha256,
        "download_url": generate_presigned_url(row.object_key, row.bucket),
    }
