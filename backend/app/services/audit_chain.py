# backend/app/services/audit_chain.py
import hashlib, json
from datetime import datetime
from sqlalchemy.orm import Session
from backend.app.models import AuditChain

GENESIS = "0" * 64


def append_audit(db: Session, payload: dict) -> AuditChain:
    """
    Append an entry to the hash chain.

    entry_hash = sha256(prev_hash || canonical_json(payload))
    """
    last = db.query(AuditChain).order_by(AuditChain.id.desc()).first()
    prev_hash = last.entry_hash if last else GENESIS

    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"))
    entry_hash = hashlib.sha256(
        (prev_hash + canonical).encode()
    ).hexdigest()

    row = AuditChain(
        prev_hash=prev_hash,
        entry_hash=entry_hash,
        payload=payload,
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


def verify_chain(db: Session) -> tuple[bool, int | None]:
    """
    Walk the chain and return (ok, first_bad_id).
    Detects truncation (genesis mismatch), mutation (hash mismatch),
    and reorder (prev_hash mismatch).
    """
    rows = db.query(AuditChain).order_by(AuditChain.id.asc()).all()
    prev = GENESIS
    for row in rows:
        canonical = json.dumps(row.payload, sort_keys=True,
                               separators=(",", ":"))
        expected = hashlib.sha256((prev + canonical).encode()).hexdigest()
        if row.prev_hash != prev or row.entry_hash != expected:
            return False, row.id
        prev = row.entry_hash
    return True, None