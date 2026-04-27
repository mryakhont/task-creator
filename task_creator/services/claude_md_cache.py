import json
import os
from pathlib import Path

import platformdirs

from task_creator.models.types import ClaudeMdCacheEntry


def _config_path() -> Path:
    base = os.environ.get("TASK_CREATOR_CONFIG_DIR") or platformdirs.user_data_dir("task-creator")
    path = Path(base)
    path.mkdir(parents=True, exist_ok=True)
    return path / "config.json"


def _load_raw() -> dict:
    path = _config_path()
    if not path.exists():
        return {}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return {}


def _save_raw(data: dict) -> None:
    path = _config_path()
    path.write_text(json.dumps(data, indent=2), encoding="utf-8")


def get_cached(cache_key: str) -> ClaudeMdCacheEntry | None:
    raw = _load_raw()
    cache = raw.get("claude_md_cache", {})
    entry_data = cache.get(cache_key)
    if entry_data is None:
        return None
    return ClaudeMdCacheEntry(
        cache_key=cache_key,
        repo_slug=entry_data.get("repo_slug", ""),
        branch=entry_data.get("branch", ""),
        content=entry_data.get("content", ""),
        fetched_at=entry_data.get("fetched_at", ""),
        status=entry_data.get("status", "ok"),
        error_message=entry_data.get("error_message"),
    )


def save_entries(entries: list[ClaudeMdCacheEntry]) -> None:
    raw = _load_raw()
    cache = raw.setdefault("claude_md_cache", {})
    for entry in entries:
        cache[entry.cache_key] = {
            "repo_slug": entry.repo_slug,
            "branch": entry.branch,
            "content": entry.content,
            "fetched_at": entry.fetched_at,
            "status": entry.status,
            "error_message": entry.error_message,
        }
    _save_raw(raw)


def get_all() -> dict[str, ClaudeMdCacheEntry]:
    raw = _load_raw()
    result = {}
    for key, entry_data in raw.get("claude_md_cache", {}).items():
        result[key] = ClaudeMdCacheEntry(
            cache_key=key,
            repo_slug=entry_data.get("repo_slug", ""),
            branch=entry_data.get("branch", ""),
            content=entry_data.get("content", ""),
            fetched_at=entry_data.get("fetched_at", ""),
            status=entry_data.get("status", "ok"),
            error_message=entry_data.get("error_message"),
        )
    return result


def clear() -> None:
    raw = _load_raw()
    raw["claude_md_cache"] = {}
    _save_raw(raw)
