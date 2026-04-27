import pytest
from task_creator.models.types import ClaudeMdCacheEntry
from task_creator.services.claude_md_cache import get_cached, save_entries, get_all, clear


def test_save_and_get(tmp_settings_dir):
    entry = ClaudeMdCacheEntry(
        cache_key="myorg/repo-a/main",
        repo_slug="repo-a",
        branch="main",
        content="# Hello",
        fetched_at="2026-04-26T10:00:00Z",
        status="ok",
    )
    save_entries([entry])
    result = get_cached("myorg/repo-a/main")
    assert result is not None
    assert result.content == "# Hello"
    assert result.status == "ok"


def test_get_cached_missing(tmp_settings_dir):
    assert get_cached("nonexistent/key") is None


def test_get_all(tmp_settings_dir):
    e1 = ClaudeMdCacheEntry(cache_key="ws/r1/main", repo_slug="r1", branch="main",
                            content="c1", fetched_at="2026-04-26T10:00:00Z", status="ok")
    e2 = ClaudeMdCacheEntry(cache_key="ws/r2/main", repo_slug="r2", branch="main",
                            content="", fetched_at="2026-04-26T10:01:00Z", status="not-found")
    save_entries([e1, e2])
    all_entries = get_all()
    assert "ws/r1/main" in all_entries
    assert "ws/r2/main" in all_entries
    assert all_entries["ws/r1/main"].content == "c1"


def test_clear(tmp_settings_dir):
    entry = ClaudeMdCacheEntry(cache_key="ws/repo/main", repo_slug="repo", branch="main",
                               content="data", fetched_at="2026-04-26T10:00:00Z", status="ok")
    save_entries([entry])
    clear()
    assert get_cached("ws/repo/main") is None
    assert get_all() == {}


def test_merge_on_save(tmp_settings_dir):
    e1 = ClaudeMdCacheEntry(cache_key="ws/r1/main", repo_slug="r1", branch="main",
                            content="v1", fetched_at="2026-04-26T10:00:00Z", status="ok")
    save_entries([e1])
    e2 = ClaudeMdCacheEntry(cache_key="ws/r2/main", repo_slug="r2", branch="main",
                            content="v2", fetched_at="2026-04-26T10:01:00Z", status="ok")
    save_entries([e2])
    all_entries = get_all()
    assert "ws/r1/main" in all_entries
    assert "ws/r2/main" in all_entries
