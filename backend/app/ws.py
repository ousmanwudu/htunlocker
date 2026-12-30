"""Tenant-scoped server-sent events for flash operation progress."""

import json
import redis.asyncio as redis
from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy.orm import Session
from sse_starlette.sse import EventSourceResponse

from backend.app.auth.security import decode_token
from backend.app.config import settings
from backend.app.database import get_db
from backend.app.auth.tenant import set_tenant_context
from backend.app.models.operation import FlashOperation

router = APIRouter()


@router.get("/stream/operations/{op_id}")
async def stream_operation(
    op_id: int,
    request: Request,
    token: str = Query(..., description="Short lived access token"),
    db: Session = Depends(get_db),
):
    try:
        claims = decode_token(token, "access")
    except HTTPException as exc:
        raise HTTPException(401, "invalid stream token") from exc

    tenant_id = claims.get("tenant_id")
    if tenant_id is None:
        raise HTTPException(403, "user is not assigned to a tenant")
    set_tenant_context(db, tenant_id)
    operation = db.query(FlashOperation).filter_by(
        id=op_id, tenant_id=tenant_id
    ).first()
    if operation is None:
        raise HTTPException(404, "operation not found")

    async def events():
        client = redis.from_url(settings.CELERY_RESULT_BACKEND)
        pubsub = client.pubsub()
        channel = f"op:{op_id}"
        await pubsub.subscribe(channel)
        try:
            while not await request.is_disconnected():
                message = await pubsub.get_message(
                    ignore_subscribe_messages=True, timeout=1.0
                )
                if message is not None:
                    data = message["data"]
                    if isinstance(data, bytes):
                        data = data.decode("utf-8")
                    try:
                        payload = json.loads(data)
                    except (TypeError, ValueError):
                        payload = {"raw": data}
                    event = "progress"
                    if payload.get("step") == "done":
                        event = "done"
                    elif payload.get("error"):
                        event = "failed"
                    yield {"event": event, "data": payload}
        finally:
            await pubsub.unsubscribe(channel)
            await pubsub.aclose()
            await client.aclose()

    return EventSourceResponse(events())
