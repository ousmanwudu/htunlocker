"""File-related API wrappers for the flash desktop client."""

from typing import Optional

from flash_desktop.api.client import ApiClient


class FilesAPI:
    def __init__(self, client: ApiClient):
        self.client = client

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

    def generate_presigned_url(self, object_key: str, bucket: Optional[str] = None) -> str:
        params: dict[str, str] = {"object_key": object_key}
        if bucket:
            params["bucket_name"] = bucket
        r = self.client.get("/files/presigned", params=params)
        r.raise_for_status()
        return r.json().get("url", "")
