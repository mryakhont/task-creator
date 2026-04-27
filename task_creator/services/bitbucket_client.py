import logging
from datetime import datetime, timezone

import httpx

from task_creator.models.types import ClaudeMdCacheEntry, RepoSummary

logger = logging.getLogger(__name__)


def _headers(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def test_connection(workspace: str, token: str) -> tuple[bool, str | None]:
    try:
        resp = httpx.get(
            "https://api.bitbucket.org/2.0/user",
            headers=_headers(token),
            timeout=10,
        )
        resp.raise_for_status()
        return True, None
    except httpx.HTTPStatusError as e:
        return False, f"HTTP {e.response.status_code}: {e.response.text[:200]}"
    except Exception as e:
        return False, str(e)


def list_repos(workspace: str, token: str) -> list[RepoSummary]:
    from task_creator.services.claude_md_cache import get_cached

    repos: list[RepoSummary] = []
    url = f"https://api.bitbucket.org/2.0/repositories/{workspace}?pagelen=100"
    while url:
        resp = httpx.get(url, headers=_headers(token), timeout=15)
        resp.raise_for_status()
        data = resp.json()
        for repo in data.get("values", []):
            slug = repo["slug"]
            branch = (repo.get("mainbranch") or {}).get("name", "main")
            cache_key = f"{workspace}/{slug}/{branch}"
            repos.append(RepoSummary(
                slug=slug,
                name=repo.get("full_name", slug),
                default_branch=branch,
                is_selected=False,
                cache_entry=get_cached(cache_key),
            ))
        url = data.get("next")
    return repos


def fetch_claude_md(
    workspace: str,
    token: str,
    repo_slug: str,
    branch: str,
) -> ClaudeMdCacheEntry:
    cache_key = f"{workspace}/{repo_slug}/{branch}"
    fetched_at = datetime.now(timezone.utc).isoformat()
    try:
        resp = httpx.get(
            f"https://api.bitbucket.org/2.0/repositories/{workspace}/{repo_slug}/src/{branch}/CLAUDE.md",
            headers=_headers(token),
            timeout=15,
        )
        if resp.status_code == 404:
            return ClaudeMdCacheEntry(
                cache_key=cache_key,
                repo_slug=repo_slug,
                branch=branch,
                content="",
                fetched_at=fetched_at,
                status="not-found",
            )
        resp.raise_for_status()
        return ClaudeMdCacheEntry(
            cache_key=cache_key,
            repo_slug=repo_slug,
            branch=branch,
            content=resp.text,
            fetched_at=fetched_at,
            status="ok",
        )
    except Exception as e:
        return ClaudeMdCacheEntry(
            cache_key=cache_key,
            repo_slug=repo_slug,
            branch=branch,
            content="",
            fetched_at=fetched_at,
            status="error",
            error_message=str(e),
        )
