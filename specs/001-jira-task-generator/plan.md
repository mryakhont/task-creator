# Implementation Plan: Jira Task Generator

**Branch**: `001-jira-task-generator` | **Date**: 2026-04-26 | **Spec**: [planning.md](../../../planning.md)
**Input**: Feature specification from `planning.md` (root)

## Summary

A Python + PySide6 native desktop application that reads requirements from Google Docs, Jira tickets, or local files, invokes the Claude CLI via `subprocess.Popen` (streaming output on a `QThread`) to generate structured Jira task JSON, and provides a review/edit UI before bulk-creating issues via the Jira REST API. Secrets (Atlassian and Bitbucket tokens) are stored in the OS keychain via the `keyring` library. Repository context is provided by fetching `CLAUDE.md` files from Bitbucket repos and caching them locally.

## Technical Context

**Language/Version**: Python 3.12+  
**Primary Dependencies**: PySide6 6.7, httpx, keyring, python-docx, pdfplumber, google-auth-oauthlib, google-api-python-client  
**Storage**: JSON config file in `platformdirs.user_data_dir` (non-sensitive settings, CLAUDE.md cache); OS keychain via `keyring` (API tokens, OAuth refresh token)  
**Testing**: pytest + pytest-qt  
**Target Platform**: macOS + Windows desktop (native Qt widgets)  
**Project Type**: desktop-app  
**Performance Goals**: Claude CLI response < 60s (streaming progress via QThread); Bitbucket repo list < 3s; Jira creation < 2s/task  
**Constraints**: Claude CLI must be installed and authenticated locally; no Anthropic SDK or API key in the app; Jira REST API v3; Bitbucket REST API 2.0 (Bearer token); offline-capable except for API calls  
**Scale/Scope**: Single-developer/small-team local tool; 10–50 tasks per session; 5–20 repos in Bitbucket workspace

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

> The constitution file contains only the blank project template — no project-specific principles have been ratified. No gates are enforced. Treating as **PASS** and proceeding.

**Post-design re-check (Phase 1)**: N/A — no active constitution rules.

## Project Structure

### Documentation (this feature)

```text
specs/001-jira-task-generator/
├── plan.md              ← this file
├── research.md          ← Phase 0 output
├── data-model.md        ← Phase 1 output
├── quickstart.md        ← Phase 1 output
├── contracts/           ← Phase 1 output
│   ├── service-api.md   ← internal service interface contracts
│   └── jira-payload.md  ← Jira REST API shapes
└── tasks.md             ← Phase 2 output (/speckit.tasks — NOT created here)
```

### Source Code (repository root)

```text
task_creator/
├── __init__.py
├── main.py                       # Entry point: QApplication + MainWindow
├── config/
│   ├── __init__.py
│   ├── settings.py               # Load/save JSON config (platformdirs)
│   └── secret_store.py           # keyring wrapper for tokens
├── services/
│   ├── __init__.py
│   ├── claude_cli.py             # subprocess.Popen wrapper + QThread worker
│   ├── jira_client.py            # Jira REST API v3 (httpx)
│   ├── bitbucket_client.py       # Bitbucket REST API 2.0 (httpx, Bearer token)
│   ├── google_docs_client.py     # Google Docs API (google-api-python-client)
│   ├── file_parser.py            # python-docx, pdfplumber, plain text
│   └── claude_md_cache.py        # CLAUDE.md local JSON cache
├── ui/
│   ├── __init__.py
│   ├── main_window.py            # QMainWindow + page navigation
│   ├── pages/
│   │   ├── settings_page.py      # QWidget: Settings form
│   │   ├── input_page.py         # QWidget: Input source selector
│   │   ├── pre_processing_page.py# QWidget: Epic name, team, repo selector
│   │   └── review_page.py        # QWidget: Task list review + create
│   └── widgets/
│       ├── task_card.py          # Custom QWidget per task
│       ├── repo_selector.py      # Bitbucket repo multi-select list
│       └── connection_status.py  # Inline test-connection badge
├── workers/
│   ├── __init__.py
│   ├── claude_worker.py          # QThread: stream Claude CLI output
│   ├── jira_worker.py            # QThread: sequential Jira creation
│   └── bitbucket_worker.py       # QThread: fetch CLAUDE.md files
└── models/
    ├── __init__.py
    └── types.py                  # dataclasses: Task, Settings, SessionConfig, etc.

tests/
├── conftest.py
├── unit/
│   ├── test_claude_cli.py
│   ├── test_file_parser.py
│   ├── test_task_formatter.py
│   └── test_claude_md_cache.py
└── integration/
    ├── test_jira_client.py       # against a mock httpx transport
    └── test_bitbucket_client.py
```

**Structure Decision**: Python package `task_creator/` at repo root. Qt's signal/slot mechanism replaces the IPC layer — `QThread` workers emit signals that drive UI updates, keeping the main thread free. No renderer/main split needed; all Python code runs in one process.

## Complexity Tracking

> No constitution violations — section not applicable.
