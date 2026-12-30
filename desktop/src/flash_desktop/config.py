from platformdirs import user_config_dir, user_cache_dir
from pathlib import Path
import json

APP_NAME = "flash-desktop"

class Config:
    def __init__(self):
        self.config_dir = Path(user_config_dir(APP_NAME))
        self.cache_dir = Path(user_cache_dir(APP_NAME))
        self.config_dir.mkdir(parents=True, exist_ok=True)
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self._file = self.config_dir / "config.json"
        self._data = self._load()

    def _load(self) -> dict:
        if self._file.exists():
            try:
                return json.loads(self._file.read_text())
            except Exception:
                return {}
        return {}

    def save(self):
        self._file.write_text(json.dumps(self._data, indent=2))

    def get(self, key: str, default=None):
        return self._data.get(key, default)

    def set(self, key: str, value):
        self._data[key] = value
        self.save()

    @property
    def api_base(self) -> str:
        return self._data.get("api_base", "http://127.0.0.1:8000/api/v1")

    @api_base.setter
    def api_base(self, v: str):
        self._data["api_base"] = v.rstrip("/")
        self.save()

    @property
    def temp_dir(self) -> Path:
        d = self.cache_dir / "tmp"
        d.mkdir(parents=True, exist_ok=True)
        return d
