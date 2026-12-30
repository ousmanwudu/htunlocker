"""Flash-operation API wrappers for the flash desktop client."""

from typing import Optional

from flash_desktop.api.client import ApiClient


class OperationsAPI:
    def __init__(self, client: ApiClient):
        self.client = client

    def enqueue_flash(
        self,
        firmware_id: int,
        partition: str,
        device_serial: Optional[str] = None,
        idempotency_key: Optional[str] = None,
        full_package: bool = False,
    ) -> dict:
        payload = {
            "firmware_id": firmware_id,
            "partition": partition,
            "full_package": full_package,
        }
        if device_serial:
            payload["device_serial"] = device_serial
        headers = {}
        if idempotency_key:
            headers["Idempotency-Key"] = idempotency_key
        r = self.client.post("/operations/flash/write", json=payload, headers=headers)
        r.raise_for_status()
        return r.json()

    def list_operations(self, limit: int = 50) -> list:
        r = self.client.get("/operations/list", params={"limit": limit})
        r.raise_for_status()
        return r.json()

    def get_operation(self, op_id: int) -> dict:
        r = self.client.get(f"/operations/{op_id}")
        r.raise_for_status()
        return r.json()

    def resume_operation(self, op_id: int) -> dict:
        r = self.client.post(f"/operations/{op_id}/resume")
        r.raise_for_status()
        return r.json()

    def local_report(self, **kwargs) -> dict:
        payload = {k: v for k, v in kwargs.items() if v is not None}
        r = self.client.post("/operations/local-report", json=payload)
        r.raise_for_status()
        return r.json()
