# Research: Jira Task Generator

**Phase**: 0 — Research  
**Branch**: `001-jira-task-generator`  
**Date**: 2026-04-26

---

## R-01: GUI Framework — PySide6 vs PyQt6

**Decision**: PySide6 6.7 (the official Qt for Python binding maintained by The Qt Company).

**Rationale**: PySide6 and PyQt6 expose an almost identical API, but PySide6 is LGPL-licensed, making it safe for use in tools distributed within a team without GPL obligations. It ships `pyside6-deploy` (based on Nuitka) and integrates with Qt Designer for `.ui` files. Qt widgets render natively on macOS and Windows — the best native look of any Python GUI framework.

**Alternatives considered**:
- PyQt6 — GPL/commercial license; functionally equivalent but licensing is riskier.
- Tkinter / CustomTkinter — built-in but limited widget set; drag-and-drop and rich list views are painful.
- wxPython — native widgets but smaller community, less maintained.
- Dear PyGui — GPU-rendered, not native-looking; overkill for a form-heavy tool.

---

## R-02: Secrets Storage — `keyring`

**Decision**: The `keyring` library for storing and retrieving API tokens from the OS keychain.

**Rationale**: `keyring` is the standard Python library for OS-level secret storage. It uses Keychain on macOS and Windows Credential Manager on Windows — no external service, no file-based secrets. The API is simple: `keyring.set_password(service, key, value)` / `keyring.get_password(service, key)`.

**Pattern**:
```python
# secret_store.py
import keyring

SERVICE = "task-creator"

def set_secret(key: str, value: str) -> None:
    keyring.set_password(SERVICE, key, value)

def get_secret(key: str) -> str | None:
    return keyring.get_password(SERVICE, key)

def delete_secret(key: str) -> None:
    try:
        keyring.delete_password(SERVICE, key)
    except keyring.errors.PasswordDeleteError:
        pass
```

**Alternatives considered**:
- Plain JSON config file — unacceptable for API tokens.
- `cryptography` + file-based — reinvents the wheel; OS keychain is already available.

---

## R-03: Threading Model — QThread Workers

**Decision**: One `QThread` subclass per background operation (Claude CLI, Jira creation, Bitbucket fetch). Workers emit Qt signals for progress and completion; the main thread (GUI) connects slots to update UI.

**Rationale**: Qt's event loop runs on the main thread. Blocking operations (subprocess, HTTP) must never run on the main thread or the UI freezes. `QThread` with signals is the idiomatic Qt pattern and avoids the GIL/asyncio interaction complexity that would come from mixing `asyncio` with Qt.

**Pattern** (Claude streaming):
```python
class ClaudeWorker(QThread):
    chunk_received = Signal(str)
    finished = Signal(str)   # full output
    error = Signal(str)

    def __init__(self, prompt: str):
        super().__init__()
        self.prompt = prompt

    def run(self) -> None:
        proc = subprocess.Popen(
            ["claude", "--print"],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
        proc.stdin.write(self.prompt)
        proc.stdin.close()
        output = ""
        for line in proc.stdout:
            output += line
            self.chunk_received.emit(line)
        proc.wait()
        if proc.returncode != 0:
            self.error.emit(proc.stderr.read())
        else:
            self.finished.emit(output.strip())
```

**Alternatives considered**:
- `asyncio` + `qasync` — adds an event loop adapter; increases complexity without benefit here since we're not doing many concurrent HTTP calls.
- `concurrent.futures.ThreadPoolExecutor` — fine for HTTP but doesn't integrate with Qt signals as cleanly.

---

## R-04: Testing Framework

**Decision**: pytest + pytest-qt.

**Rationale**: `pytest-qt` provides a `qtbot` fixture that creates and manages `QWidget` instances in tests, simulates user interaction, and waits for signals. `pytest` is the Python standard for unit and integration testing. No separate E2E framework is needed for Phase 1 — pytest-qt covers widget interaction at an integration level.

**Alternatives considered**:
- unittest — more verbose; pytest is the modern default.
- pytest-pyside6 — a thin wrapper; pytest-qt already supports PySide6.

---

## R-05: Google Docs OAuth2 Flow

**Decision**: OAuth2 Authorization Code flow with PKCE, using `google-auth-oauthlib`. The consent URL is opened in the user's default browser via `webbrowser.open()`. A local `http.server` on a random loopback port captures the callback and extracts the authorization code.

**Rationale**: This is the RFC 8252 approved flow for native/desktop apps. `google-auth-oauthlib` handles PKCE, token exchange, and refresh automatically. The refresh token is stored in the OS keychain via `keyring`.

**Scopes needed**: `https://www.googleapis.com/auth/documents.readonly`

**Libraries**: `google-auth-oauthlib`, `google-api-python-client`

**Alternatives considered**:
- `pyoauth2` — less maintained; `google-auth-oauthlib` is the official library.

---

## R-06: Bitbucket API Authentication

**Decision**: Bearer token auth with `Authorization: Bearer <api_token>` header for all Bitbucket REST API 2.0 calls, using a Bitbucket HTTP Access Token (workspace scope).

**Rationale**: Bitbucket Cloud HTTP Access Tokens use Bearer auth directly — no username required. The token is generated in Bitbucket workspace settings under Access Tokens with `Repositories: Read` scope. Simpler and more secure than App Passwords (no username coupling).

**Key endpoints used**:
- `GET /2.0/repositories/{workspace}?pagelen=100` — list repos
- `GET /2.0/repositories/{workspace}/{slug}/src/{branch}/CLAUDE.md` — fetch CLAUDE.md content

**Auth header**:
```
Authorization: Bearer <api_token>
```

**Alternatives considered**:
- Basic Auth with App Password — requires both username and token; more fragile.
- OAuth2 for Bitbucket — full consent flow; overkill for a static personal/team token.

---

## R-07: Claude CLI Invocation + Output Parsing

**Decision**: `subprocess.Popen(['claude', '--print'])` with `stdin=PIPE, stdout=PIPE, text=True`. Run in a `QThread` worker, streaming stdout lines to the UI via signals. Parse full output as JSON on completion.

**Rationale**: `subprocess.Popen` with `text=True` gives clean line-by-line streaming. The `--print` flag disables interactive mode. JSON parsing happens after the process closes to avoid partial-parse issues.

**Error handling**:
- Non-zero exit code → emit `error` signal with stderr content
- `json.JSONDecodeError` → show raw output; allow user to retry or add tasks manually
- `FileNotFoundError` (claude not on PATH) → show setup dialog on app launch

**Claude CLI check on launch**:
```python
import shutil
if shutil.which("claude") is None:
    QMessageBox.warning(None, "Claude CLI not found",
        "Install Claude Code CLI and run `claude login` before using this app.")
```

---

## R-08: Jira REST API v3 — Issue Creation

**Decision**: `httpx` for all HTTP calls. `POST /rest/api/3/issue` with `Authorization: Basic base64(email:api_token)`. Tasks created sequentially in a `QThread` worker; `depends_on` mapped to Jira issue links via `POST /rest/api/3/issueLink`.

**Payload**: Jira ADF (Atlassian Document Format) for the description field. Acceptance criteria embedded as a bullet list in the ADF description (avoids custom-field discovery complexity in MVP).

**Alternatives considered**:
- `requests` — synchronous like `httpx`; `httpx` has a cleaner API and built-in timeout handling.
- `atlassian-python-api` — high-level wrapper but hides the payload structure; easier to control ADF directly.

---

## R-09: Local File Parsing

**Decision**:
- `.md` / `.txt` — `pathlib.Path.read_text(encoding="utf-8")`
- `.docx` — `python-docx` (`Document(path).paragraphs`)
- `.pdf` — `pdfplumber` (`pdfplumber.open(path).pages[i].extract_text()`)

**Rationale**: `python-docx` is the standard for `.docx` reading. `pdfplumber` produces cleaner text than `pypdf` for complex layouts and handles multi-column PDFs better.

**Alternatives considered**:
- `pypdf` — simpler but worse text extraction quality on formatted PDFs.
- `mammoth` (Node.js) — not applicable in Python.

---

## R-10: Config Storage

**Decision**: JSON file in `platformdirs.user_data_dir("task-creator")` for non-sensitive config. Sensitive fields (tokens) are stored in the OS keychain via `keyring` and are never written to the JSON file.

**Rationale**: `platformdirs` gives the correct platform-specific path (`~/Library/Application Support/task-creator/` on macOS, `%APPDATA%\task-creator\` on Windows). The JSON file is human-readable for debugging but contains no secrets.

**Config file structure**:
```json
{
  "jira_base_url": "https://myorg.atlassian.net",
  "atlassian_email": "dev@example.com",
  "default_project_key": "PROJ",
  "bitbucket_workspace": "myorg",
  "team_name": "BACKEND",
  "claude_md_cache": {
    "myorg/repo-a/main": {
      "content": "...",
      "fetched_at": "2026-04-26T10:00:00Z",
      "status": "ok"
    }
  }
}
```

---

## R-11: Distribution

**Decision**: PyInstaller for packaging into a standalone executable (`.app` on macOS, `.exe` on Windows).

**Rationale**: PyInstaller bundles the Python interpreter and all dependencies into a single distributable. PySide6 has official PyInstaller support. No Python installation required on the end-user machine.

**Alternatives considered**:
- `pyside6-deploy` (Nuitka-based) — produces smaller binaries but more complex build setup.
- Briefcase — higher-level but less control over the bundle.

---

## Summary of Decisions

| ID | Topic | Decision |
|----|-------|----------|
| R-01 | GUI framework | PySide6 6.7 |
| R-02 | Secrets | `keyring` (OS keychain) |
| R-03 | Threading | `QThread` workers + Qt signals |
| R-04 | Testing | pytest + pytest-qt |
| R-05 | Google OAuth | Loopback redirect + `google-auth-oauthlib` |
| R-06 | Bitbucket auth | Bearer token (HTTP Access Token) |
| R-07 | Claude CLI | `subprocess.Popen` in `QThread`, stream via signals |
| R-08 | Jira API | `httpx` + REST v3; criteria in ADF description |
| R-09 | File parsing | `python-docx` (docx), `pdfplumber` (pdf), `pathlib` (md/txt) |
| R-10 | Config storage | `platformdirs` JSON + `keyring` for secrets |
| R-11 | Distribution | PyInstaller |
