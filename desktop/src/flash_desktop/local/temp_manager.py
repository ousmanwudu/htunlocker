"""Temporary directory lifecycle management for the flash desktop client."""

from __future__ import annotations

import shutil
import tempfile
from pathlib import Path


class TempManager:
    """Manages creation and cleanup of temporary directories for flashing."""

    def __init__(self, base: str | None = None):
        self._base = Path(base) if base else None
        self._dirs: list[Path] = []

    def create(self, prefix: str = "flash_desktop_") -> Path:
        if self._base:
            self._base.mkdir(parents=True, exist_ok=True)
            tmp = Path(tempfile.mkdtemp(prefix=prefix, dir=self._base))
        else:
            tmp = Path(tempfile.mkdtemp(prefix=prefix))
        self._dirs.append(tmp)
        return tmp

    def cleanup(self, path: Path | None = None) -> None:
        if path is not None:
            try:
                shutil.rmtree(path, ignore_errors=True)
            except Exception:
                pass
            self._dirs = [d for d in self._dirs if d != path]
        else:
            for d in self._dirs:
                try:
                    shutil.rmtree(d, ignore_errors=True)
                except Exception:
                    pass
            self._dirs.clear()

    def cleanup_all(self) -> None:
        self.cleanup(None)
