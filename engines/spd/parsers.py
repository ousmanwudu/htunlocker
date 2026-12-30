import re
from typing import Iterator

# spd_dump lines look roughly like:
#   "Read Flash: 0x... - 0x... 100%"
#   "write part: boot 0x... OK"
#   "fdl2 loaded"
PROGRESS_RE = re.compile(r"(\d{1,3})%\s*(?:of\s+)?(\S*)")
STEP_RE = re.compile(r"(?:read|write|erase)\s+part[:\s]+(\S+)", re.I)


def parse_spd_output(lines: Iterator[str]) -> Iterator[dict]:
    """
    Yield dicts: {progress: int, step: str, raw: str}
    The caller maps this into 0-100 of the overall operation.
    """
    for line in lines:
        m = PROGRESS_RE.search(line)
        if m:
            yield {
                "progress": int(m.group(1)),
                "step": m.group(2) or "transfer",
                "raw": line.strip(),
            }
            continue
        s = STEP_RE.search(line)
        if s:
            yield {
                "progress": None,      # step boundary, no pct
                "step": f"{s.group(1)}",
                "raw": line.strip(),
            }


def _run_streaming(self, args, on_event, timeout=600):
    proc = subprocess.Popen(
        [self.tool] + args,
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
    )
    try:
        for event in parse_spd_output(iter(proc.stdout.readline, "")):
            on_event(event)
        proc.wait(timeout=timeout)
    finally:
        if proc.poll() is None:
            proc.kill()
    return proc.returncode