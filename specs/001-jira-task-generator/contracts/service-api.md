# Service API Contract

**Phase**: 1 — Design  
**Branch**: `001-jira-task-generator`  
**Date**: 2026-04-26

Defines the public interface of each service module in `task_creator/services/`. These are called directly from UI code (pages/widgets) — there is no IPC layer. Background operations are wrapped in `QThread` workers in `task_creator/workers/`.

---

## `config/settings.py`

```python
def load_settings() -> Settings:
    """Load non-sensitive settings from JSON config file. Missing keys get defaults."""

def save_settings(settings: Settings) -> None:
    """Write non-sensitive fields to JSON config file."""
```

## `config/secret_store.py`

```python
def set_secret(key: str, value: str) -> None:
    """Store value in OS keychain under service='task-creator'."""

def get_secret(key: str) -> str | None:
    """Retrieve value from OS keychain. Returns None if not set."""

def delete_secret(key: str) -> None:
    """Remove key from OS keychain. Silent if key does not exist."""
```

---

## `services/file_parser.py`

```python
def parse_file(file_path: str) -> str:
    """
    Extract plain text from a local file.
    Supports: .md, .txt (UTF-8 read), .docx (python-docx), .pdf (pdfplumber).
    Raises: ValueError for unsupported extensions.
            IOError if the file cannot be read.
    """
```

---

## `services/claude_cli.py`

Direct use is via `ClaudeWorker` (QThread). This module provides the low-level function:

```python
def check_claude_installed() -> tuple[bool, str | None]:
    """
    Returns (True, version_string) if `claude --version` succeeds.
    Returns (False, None) if claude is not on PATH.
    """

def build_prompt(
    requirement_text: str,
    repo_contexts: list[tuple[str, str]],  # [(repo_name, claude_md_content), ...]
    team_name: str,
) -> str:
    """
    Assemble the full prompt string sent to the Claude CLI.
    repo_contexts is empty if no repos are selected.
    """
```

`ClaudeWorker` (in `workers/claude_worker.py`) runs `subprocess.Popen` on a `QThread` and emits:
- `chunk_received(str)` — each stdout line as it arrives
- `finished(str)` — full trimmed stdout when process exits 0
- `error(str)` — stderr content when process exits non-0

---

## `services/jira_client.py`

```python
def test_connection(base_url: str, email: str, token: str) -> tuple[bool, str | None]:
    """
    GET /rest/api/3/myself. Returns (True, None) on success or (False, error_msg).
    """

def create_issue(
    base_url: str,
    email: str,
    token: str,
    project_key: str,
    task: Task,
    team_name: str,
    epic_name: str,
    epic_key: str | None = None,
) -> tuple[str, str]:
    """
    POST /rest/api/3/issue. Returns (jira_key, jira_url).
    Raises: httpx.HTTPStatusError on 4xx/5xx.
    """

def link_issues(
    base_url: str,
    email: str,
    token: str,
    blocker_key: str,
    blocked_key: str,
) -> None:
    """
    POST /rest/api/3/issueLink with type 'Blocks'.
    blocker_key is blocked by blocked_key → blocked_key blocks blocker_key.
    Silent on 404 (link type not found in Jira instance).
    """
```

`JiraWorker` (in `workers/jira_worker.py`) runs sequential creation on a `QThread` and emits:
- `task_created(task_id: str, jira_key: str, jira_url: str)`
- `task_failed(task_id: str, error: str)`
- `finished()`

---

## `services/bitbucket_client.py`

```python
def test_connection(workspace: str, token: str) -> tuple[bool, str | None]:
    """
    GET /2.0/user with Bearer token. Returns (True, None) or (False, error_msg).
    """

def list_repos(workspace: str, token: str) -> list[RepoSummary]:
    """
    GET /2.0/repositories/{workspace}?pagelen=100 (paginated).
    Returns list of RepoSummary with is_selected=False and cache_entry populated from cache.
    Raises: httpx.HTTPStatusError on auth failure.
    """

def fetch_claude_md(
    workspace: str,
    token: str,
    repo_slug: str,
    branch: str,
) -> ClaudeMdCacheEntry:
    """
    GET /2.0/repositories/{workspace}/{slug}/src/{branch}/CLAUDE.md.
    Returns ClaudeMdCacheEntry with status='ok', 'not-found', or 'error'.
    Never raises — errors are captured in the entry.
    """
```

`BitbucketWorker` (in `workers/bitbucket_worker.py`) fetches multiple repos in a `QThread` and emits:
- `repo_fetched(entry: ClaudeMdCacheEntry)`
- `finished(entries: list[ClaudeMdCacheEntry])`

---

## `services/claude_md_cache.py`

```python
def get_cached(cache_key: str) -> ClaudeMdCacheEntry | None:
    """Return cached entry for key, or None if not cached."""

def save_entries(entries: list[ClaudeMdCacheEntry]) -> None:
    """Write entries to the JSON config file. Merges with existing cache."""

def get_all() -> dict[str, ClaudeMdCacheEntry]:
    """Return full cache as {cache_key: entry}."""

def clear() -> None:
    """Remove all entries from the cache."""
```

---

## `services/google_docs_client.py`

```python
def get_auth_url(client_id: str, client_secret: str, redirect_port: int) -> str:
    """
    Build the Google OAuth2 consent URL for the Documents readonly scope.
    Opens a local loopback server on redirect_port to capture the callback.
    """

def exchange_code(
    client_id: str,
    client_secret: str,
    redirect_port: int,
    code: str,
) -> str:
    """
    Exchange authorization code for tokens. Returns refresh_token.
    Stores refresh_token in keyring.
    """

def fetch_doc(doc_id: str, refresh_token: str, section: str | None = None) -> str:
    """
    Fetch document via Google Docs REST API and return plain text.
    If section is given, returns only text under that heading.
    Raises: google.auth.exceptions.RefreshError if token is expired/revoked.
    """

def is_connected() -> bool:
    """Return True if a refresh token is stored in keyring."""

def disconnect() -> None:
    """Delete stored Google refresh token from keyring."""
```
