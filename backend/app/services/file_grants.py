# backend/app/services/file_grants.py
from sqlalchemy.orm import Session
from sqlalchemy import text
from backend.app.models import FileGrant, File as FileModel


def grant_file(db: Session, file_id: str, grantee_tenant_id: int,
               granted_by: int, note: str | None = None) -> FileGrant:
    """
    Grant a file to another tenant. The composite FK enforces that the
    file and the grant share the same tenant_id, so this function can only
    succeed when the file actually belongs to grantee_tenant_id.

    Wait — that is the opposite of sharing. Re-read:
    The FK ensures the GRANT's tenant_id matches the FILE's tenant_id.
    To share across tenants, the grant row must carry the OWNER's tenant_id
    (so the FK holds), and a separate `grantee_tenant_id` column records
    who may access it. RLS then needs two policies: owner sees own rows,
    grantee sees rows where grantee_tenant_id = current tenant.
    """
    # This is the corrected model: file_grants carries owner tenant_id
    # (for the FK) plus grantee_tenant_id (for RLS visibility).
    ...