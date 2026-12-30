"""High-level API endpoint wrappers for the flash desktop client.

Groups backend routes by domain and exposes simple methods that delegate to
the sync :class:`~flash_desktop.api.client.ApiClient` (which handles JWT
refresh transparently). Designed to be called from QThreadPool workers, not
the UI thread.
"""

from typing import Any, Optional

from flash_desktop.api.client import ApiClient


class Endpoints:
    def __init__(self, client: ApiClient):
        self.client = client

    # ------------------------------------------------------------------ auth
    def login(self, username: str, password: str) -> dict:
        r = self.client.post(
            "/auth/login",
            json={"username": username, "password": password},
        )
        r.raise_for_status()
        return r.json()

    def health(self) -> dict:
        r = self.client.get("/health")
        r.raise_for_status()
        return r.json()

    def me(self) -> dict:
        r = self.client.get("/auth/me")
        r.raise_for_status()
        return r.json()

    # ----------------------------------------------------------------- firmware
    def list_firmwares(self) -> list[dict]:
        r = self.client.get("/firmwares")
        r.raise_for_status()
        return r.json()

    def list_chipsets(self) -> list[dict]:
        r = self.client.get("/devices/chipsets")
        r.raise_for_status()
        return r.json()

    def get_firmware(self, firmware_id: int) -> dict:
        r = self.client.get(f"/firmwares/{firmware_id}")
        r.raise_for_status()
        return r.json()

    def register_firmware(
        self,
        name: str,
        chipset: str,
        android_version: Optional[str] = None,
        build_number: Optional[str] = None,
        storage: str = "UNKNOWN",
    ) -> dict:
        payload: dict[str, Any] = {
            "name": name,
            "chipset": chipset,
            "storage": storage,
        }
        if android_version:
            payload["android_version"] = android_version
        if build_number:
            payload["build_number"] = build_number
        r = self.client.post("/firmwares/register", json=payload)
        r.raise_for_status()
        return r.json()

    def ingest_package(
        self,
        package_file,
        chipset_id: int,
        name: str,
        package_type: str = "mtk_zip",
        android_version: Optional[str] = None,
    ) -> dict:
        files = {"package": (package_file.name, package_file, "application/octet-stream")}
        data = {
            "chipset_id": str(chipset_id),
            "name": name,
            "package_type": package_type,
        }
        if android_version:
            data["android_version"] = android_version
        r = self.client.post("/firmwares/ingest-package", files=files, data=data)
        r.raise_for_status()
        return r.json()

    # ----------------------------------------------------------------- operations
    def enqueue_flash(
        self,
        firmware_id: int,
        partition: str,
        device_serial: Optional[str] = None,
        idempotency_key: Optional[str] = None,
        full_package: bool = False,
    ) -> dict:
        payload: dict[str, Any] = {
            "firmware_id": firmware_id,
            "partition": partition,
            "full_package": full_package,
        }
        if device_serial:
            payload["device_serial"] = device_serial
        headers: dict[str, str] = {}
        if idempotency_key:
            headers["Idempotency-Key"] = idempotency_key
        r = self.client.post("/operations/flash/write", json=payload, headers=headers)
        r.raise_for_status()
        return r.json()

    def list_operations(self, limit: int = 50) -> list[dict]:
        r = self.client.get("/operations/list", params={"limit": limit})
        r.raise_for_status()
        return r.json()

    def get_operation(self, op_id: int) -> dict:
        r = self.client.get(f"/operations/{op_id}")
        r.raise_for_status()
        return r.json()

    def get_operation_partitions(self, op_id: int) -> list[dict]:
        r = self.client.get(f"/operations/{op_id}/partitions")
        r.raise_for_status()
        return r.json()

    def cancel_operation(self, op_id: int) -> dict:
        r = self.client.post(f"/operations/{op_id}/cancel")
        r.raise_for_status()
        return r.json()

    def get_firmware_verifications(self, firmware_id: int) -> list[dict]:
        r = self.client.get(f"/firmwares/{firmware_id}/verifications")
        r.raise_for_status()
        return r.json()

    def get_firmware_avb(self, firmware_id: int) -> list[dict]:
        r = self.client.get(f"/firmwares/{firmware_id}/avb-verifications")
        r.raise_for_status()
        return r.json()

    def resume_operation(self, op_id: int) -> dict:
        r = self.client.post(f"/operations/{op_id}/resume")
        r.raise_for_status()
        return r.json()

    def local_report(
        self,
        firmware_id: Optional[int] = None,
        engine: Optional[str] = None,
        mode: Optional[str] = None,
        partition: Optional[str] = None,
        status: Optional[str] = None,
        error_message: Optional[str] = None,
    ) -> dict:
        payload: dict[str, Any] = {}
        if firmware_id is not None:
            payload["firmware_id"] = firmware_id
        if engine:
            payload["engine"] = engine
        if mode:
            payload["mode"] = mode
        if partition:
            payload["partition"] = partition
        if status:
            payload["status"] = status
        if error_message:
            payload["error_message"] = error_message
        r = self.client.post("/operations/local-report", json=payload)
        r.raise_for_status()
        return r.json()

    # ------------------------------------------------------------------ devices
    def scan_devices(self) -> list[dict]:
        r = self.client.get("/devices/scan")
        r.raise_for_status()
        return r.json()

    # ---------------------------------------------------------------------- files
    def upload_file(self, upload_file, kind: str = "image") -> dict:
        files = {"file": (upload_file.name, upload_file, "application/octet-stream")}
        data = {"kind": kind}
        r = self.client.post("/files/upload", files=files, data=data)
        r.raise_for_status()
        return r.json()

    def get_file(self, file_id: str) -> dict:
        r = self.client.get(f"/files/{file_id}")
        r.raise_for_status()
        return r.json()

    def report_local_operation(self, payload: dict) -> dict:
        r = self.client.post("/operations/local-report", json=payload)
        r.raise_for_status()
        return r.json()
