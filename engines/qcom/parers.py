import re
from typing import Iterator

PCT_RE = re.compile(r"(\d{1,3})%")
ACK_RE = re.compile(r'<response\s+value="ACK"\s*/?>')
ERR_RE = re.compile(r'<response\s+value="(NAK|ERROR)"')


def parse_edl_output(lines: Iterator[str]) -> Iterator[dict]:
    """
    edl emits:
      - progress lines with percentages during write/read
      - XML responses: <response value="ACK"/>
      - errors: <response value="NAK"/>
    """
    for line in lines:
        stripped = line.strip()
        if not stripped:
            continue
        if ACK_RE.search(stripped):
            yield {"event": "ack", "raw": stripped}
            continue
        if ERR_RE.search(stripped):
            yield {"event": "nak", "raw": stripped}
            continue
        m = PCT_RE.search(stripped)
        if m:
            yield {
                "event": "progress",
                "progress": int(m.group(1)),
                "raw": stripped,
            }