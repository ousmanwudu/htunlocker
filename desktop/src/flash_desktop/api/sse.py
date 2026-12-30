
import json
import httpx
from typing import Iterator
from flash_desktop.api.client import ApiClient


def stream_operation(client: ApiClient, op_id: int,
                     last_event_id: str | None = None,
                     timeout: float = 3600.0) -> Iterator[dict]:
    url = f"{client.config.api_base}/stream/operations/{op_id}"
    params = {"token": client._access}
    headers = {"Accept": "text/event-stream"}
    if last_event_id:
        headers["Last-Event-ID"] = last_event_id

    with httpx.Client(timeout=timeout) as http:
        with http.stream("GET", url,
                         params=params, headers=headers) as r:
            r.raise_for_status()
            event_name: str | None = None
            event_id: str | None = None
            data_buf: list[str] = []
            for line in r.iter_lines():
                if line == "":
                    if data_buf:
                        raw = "\n".join(data_buf)
                        try:
                            payload = json.loads(raw)
                        except Exception:
                            payload = {"raw": raw}
                        out = {"event": event_name or "message",
                               "data": payload}
                        if event_id:
                            out["id"] = event_id
                        yield out
                    event_name = None
                    event_id = None
                    data_buf = []
                elif line.startswith("event:"):
                    event_name = line[6:].strip()
                elif line.startswith("id:"):
                    event_id = line[3:].strip()
                elif line.startswith("data:"):
                    data_buf.append(line[5:].strip())