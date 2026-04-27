import json
import os
from pathlib import Path

import platformdirs

from task_creator.models.types import Settings


def _config_path() -> Path:
    base = os.environ.get("TASK_CREATOR_CONFIG_DIR") or platformdirs.user_data_dir("task-creator")
    path = Path(base)
    path.mkdir(parents=True, exist_ok=True)
    return path / "config.json"


def load_settings() -> Settings:
    path = _config_path()
    if not path.exists():
        return Settings()
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return Settings()
    s = Settings()
    for f in Settings.__dataclass_fields__:
        if f in data:
            setattr(s, f, data[f])
    return s


def save_settings(settings: Settings) -> None:
    path = _config_path()
    try:
        existing: dict = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    except (json.JSONDecodeError, OSError):
        existing = {}
    for f in Settings.__dataclass_fields__:
        existing[f] = getattr(settings, f)
    path.write_text(json.dumps(existing, indent=2), encoding="utf-8")
