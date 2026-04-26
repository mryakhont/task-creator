# Quickstart: Jira Task Generator

**Phase**: 1 — Design  
**Branch**: `001-jira-task-generator`  
**Date**: 2026-04-26

---

## Prerequisites

- Python 3.12+
- Claude CLI installed and authenticated (`claude --version` works in terminal)
- A Jira Cloud instance with an Atlassian API token
- (Optional) A Bitbucket Cloud workspace HTTP Access Token (`Repositories: Read` scope)
- (Optional) A Google Cloud project with the Docs API enabled and an OAuth 2.0 Client ID (Desktop app type)

---

## 1. Create Virtual Environment and Install Dependencies

```bash
python -m venv .venv
source .venv/bin/activate        # macOS / Linux
# .venv\Scripts\activate         # Windows

pip install PySide6 httpx keyring python-docx pdfplumber \
            google-auth-oauthlib google-api-python-client platformdirs

pip install --dev pytest pytest-qt
```

---

## 2. Project Layout

```
task_creator/         # main package
tests/
pyproject.toml        # or setup.cfg
```

Minimal `pyproject.toml`:

```toml
[build-system]
requires = ["setuptools>=68"]
build-backend = "setuptools.backends.legacy:build"

[project]
name = "task-creator"
version = "0.1.0"
requires-python = ">=3.12"
dependencies = [
  "PySide6>=6.7",
  "httpx>=0.27",
  "keyring>=25",
  "python-docx>=1.1",
  "pdfplumber>=0.11",
  "google-auth-oauthlib>=1.2",
  "google-api-python-client>=2.130",
  "platformdirs>=4.2",
]

[project.scripts]
task-creator = "task_creator.main:main"

[tool.pytest.ini_options]
testpaths = ["tests"]
```

---

## 3. Run the App

```bash
python -m task_creator.main
```

On first launch the app checks for the Claude CLI:

```python
# task_creator/main.py
import shutil
from PySide6.QtWidgets import QApplication, QMessageBox
from task_creator.ui.main_window import MainWindow

def main():
    app = QApplication([])
    if shutil.which("claude") is None:
        QMessageBox.warning(
            None,
            "Claude CLI not found",
            "Install Claude Code CLI and run `claude login` before using this app.",
        )
    window = MainWindow()
    window.show()
    app.exec()
```

---

## 4. Configure Settings

Open the Settings page and fill in:

| Field | Example |
|-------|---------|
| Jira Base URL | `https://myorg.atlassian.net` |
| Atlassian Email | `dev@example.com` |
| Atlassian API Token | (generate at id.atlassian.com) |
| Default Project Key | `PROJ` |
| Bitbucket Workspace | `myorg` |
| Bitbucket API Token | (HTTP Access Token, Repositories: Read) |
| Team Name | `BACKEND` |

Click **Test Connection** next to each section to verify before saving.

---

## 5. Generate Tasks — Happy Path

1. **Input** → choose `Local File` → select a `.md` requirements doc
2. **Pre-Processing** → enter Epic Name (e.g. `User Auth Revamp`) → select Bitbucket repos (optional)
3. **Generate** → `ClaudeWorker` (QThread) streams output live to the review panel
4. **Review** → edit tasks inline, drag to reorder, delete unwanted tasks
5. **Create All** → `JiraWorker` (QThread) creates tasks sequentially with `is blocked by` links

---

## 6. Running Tests

```bash
pytest                           # all tests
pytest tests/unit/               # unit tests only
pytest -k "test_file_parser"     # single test module
```

---

## 7. Build a Standalone Executable

```bash
pip install pyinstaller

pyinstaller --onefile --windowed \
  --name "TaskCreator" \
  task_creator/main.py
```

Output: `dist/TaskCreator.app` (macOS) or `dist/TaskCreator.exe` (Windows).

---

## Common Issues

| Issue | Fix |
|-------|-----|
| `claude: command not found` | Install Claude Code CLI; ensure it's on `PATH` |
| Jira 401 Unauthorized | Regenerate API token; verify the email field matches the account |
| `keyring` backend error on Linux | Install `python3-secretstorage` or `python3-gnome-keyring` |
| Google OAuth redirect fails | Add `http://127.0.0.1` to Authorized Redirect URIs in Google Cloud Console |
| PySide6 import error | Ensure `pip install PySide6` ran inside the active venv |
