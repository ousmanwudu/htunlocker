import hashlib, uuid
from pathlib import Path
from fastapi import UploadFile
from fastapi import HTTPException
from sqlalchemy.orm import Session
from backend.app.models import FileObject as FileModel
from backend.app.services.s3_client import s3_client

CHUNK = 8 * 1024 * 1024  # 8 MiB
FILE_KINDS = {
    "scatter", "da", "preloader", "fdl1", "fdl2", "pac",
    "programmer", "rawprogram", "patch", "payload", "image",
}

def _hash_file(upload: UploadFile) -> tuple[str, int]:
    h = hashlib.sha256()
    size = 0
    upload.file.seek(0)
    while chunk := upload.file.read(CHUNK):
        h.update(chunk)
        size += len(chunk)
    upload.file.seek(0)
    return h.hexdigest(), size


def ingest_file(
    db: Session, upload: UploadFile, kind: str,
    bucket: str = "firmware",
    tenant_id: int | None = None,
) -> FileModel:
    """
    Hash, dedup, upload to MinIO, and record in `files`.
    Idempotent: same (bucket, kind, sha256) returns existing row.
    """
    kind_name = kind.value if hasattr(kind, "value") else str(kind)
    if kind_name not in FILE_KINDS:
        raise HTTPException(
            status_code=400,
            detail=f"unsupported file kind: {kind_name}",
        )

    sha, size = _hash_file(upload)

    existing = (
        db.query(FileModel)
        .filter_by(bucket=bucket, kind=kind_name, sha256=sha,
                   tenant_id=tenant_id)
        .first()
    )
    if existing:
        return existing

    ext = Path(upload.filename or "blob").suffix
    owner_prefix = f"{tenant_id}/" if tenant_id is not None else "shared/"
    object_key = f"{owner_prefix}{kind_name}/{sha[:2]}/{sha}{ext}"

    s3_client.upload_fileobj(
        upload.file, bucket, object_key,
        ExtraArgs={"ContentType": "application/octet-stream"},
    )

    row = FileModel(
        id=uuid.uuid4(),
        tenant_id=tenant_id,
        bucket=bucket,
        object_key=object_key,
        filename=upload.filename or object_key,
        kind=kind_name,
        size_bytes=size,
        sha256=sha,
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return row
