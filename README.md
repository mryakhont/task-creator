# Task Creator

A desktop developer tool that reads requirements from various sources, analyzes them with [Claude CLI](https://claude.ai/code), and breaks them down into actionable Jira tasks — ready for review, editing, and bulk creation.

## Features

- **Multiple input sources** — Google Docs, Jira tickets, and local files (`.md`, `.txt`, `.docx`, `.pdf`)
- **Repository context** — fetches `CLAUDE.md` files from Bitbucket repos (or a local path) to give Claude architectural context
- **AI-powered task breakdown** — uses the locally installed Claude CLI; no Anthropic API key required
- **Review & edit UI** — edit, reorder, add, or delete generated tasks before pushing to Jira
- **Jira integration** — creates issues via the Jira REST API with type, priority, acceptance criteria, and `depends_on` links

## Task Title Convention

```
[<team-name>] <Epic-name> - <Task name>
```

Examples:
```
[BACKEND] User Auth Revamp - Add OAuth2 login endpoint
[BACKEND] User Auth Revamp - Migrate session tokens to JWT
[BACKEND-QA] User Auth Revamp - Testing
```

A QA task is always auto-appended as the final item and cannot be deleted or renamed.

## Requirements

- Python 3.12+
- [Claude CLI](https://claude.ai/code) installed and authenticated locally
- A Jira account with an [Atlassian API token](https://id.atlassian.com/manage-profile/security/api-tokens)

## Installation

```bash
# Clone the repo
git clone https://github.com/mrtu/task-creator.git
cd task-creator

# Create and activate a virtual environment
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate

# Install dependencies
pip install -e .
```

## Running

```bash
python run.py
# or, after pip install -e .:
task-creator
```

## Development

```bash
pip install -e ".[dev]"
pytest
```

## Configuration

On first launch, open the **Settings** screen and fill in:

| Section    | Fields                                                   |
|------------|----------------------------------------------------------|
| Atlassian  | Jira base URL, account email, API token, default project |
| Bitbucket  | Workspace slug, API token                                |
| Task       | Default team name (used as prefix in task titles)        |

Sensitive tokens are stored in the OS keychain via `keyring`. All other settings are saved in `platformdirs.user_data_dir`.

## Architecture

```
Input Layer  →  Pre-Processing Config  →  Claude CLI  →  Review & Edit UI  →  Jira REST API
```

See [planning.md](planning.md) for the full architecture, module breakdown, and phased rollout plan.

## License

[MIT](LICENSE)
