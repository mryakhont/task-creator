# Jira Task Generator — Planning Document

## Overview

A developer tool that reads requirements from various sources (Google Docs, Jira tickets, local files), analyzes them alongside repository context using the local **Claude CLI**, and breaks them down into actionable Jira tasks — ready for review, editing, and bulk or individual creation in Jira.

---

## Goals

- Reduce manual effort in translating requirements into Jira tasks
- Keep tasks implementation-focused (no detail design embedded)
- Give the developer full control before anything hits Jira
- Support multiple input sources without switching contexts
- Leverage Claude CLI already installed locally — no Anthropic SDK or API key needed

---

## Architecture Overview

```
┌──────────────────────────────────────────────────────────────────┐
│                         Settings Screen                          │
│  Atlassian API Token | Jira Base URL | Jira Project              │
│  Bitbucket API Token | Workspace     | Team Name                 │
└──────────────────────────────────────────────────────────────────┘
                               │
                               ▼
┌──────────────────────────────────────────────────────────────────┐
│                          Input Layer                             │
│  ┌──────────────┐  ┌──────────────┐  ┌────────────────────────┐ │
│  │  Google Doc  │  │ Jira Ticket  │  │     Local File         │ │
│  │ (section or  │  │ (desc +      │  │ (.md/.txt/.docx/.pdf)  │ │
│  │  full doc)   │  │  comments)   │  │                        │ │
│  └──────┬───────┘  └──────┬───────┘  └──────────┬─────────────┘ │
└─────────┼─────────────────┼────────────────────┼────────────────┘
          └─────────────────┼────────────────────┘
                            ▼
┌──────────────────────────────────────────────────────────────────┐
│                    Pre-Processing Config                         │
│  Epic Name (optional):  [ __________________________ ]           │
│  Team Name (from settings, editable per session):  [ _________ ] │
│                                                                  │
│  Repository Context (optional):                                  │
│  ┌────────────────────────────────────────────────────────────┐  │
│  │  Source: ● Bitbucket API   ○ Local Path                   │  │
│  │  [ Select Repositories ▾ ]   [ Re-read CLAUDE.md files ]  │  │
│  │  Cached: repo-a ✓  repo-b ✓  repo-c ✗                    │  │
│  └────────────────────────────────────────────────────────────┘  │
└──────────────────────────────────────────────────────────────────┘
                            ▼
┌──────────────────────────────────────────────────────────────────┐
│                      Processing Layer                            │
│                                                                  │
│   Requirement Text  +  CLAUDE.md Contents (cached)              │
│                     │                                            │
│                     ▼                                            │
│          claude CLI  (local installation)                        │
│          Invoked via child_process.spawn                         │
│          Prompt: break into Jira tasks                           │
│          (no detail design, impl-focused)                        │
│                     │                                            │
│                     ▼                                            │
│          JSON task array + 1 QA task (auto-appended)            │
└──────────────────────────┬───────────────────────────────────────┘
                           ▼
┌──────────────────────────────────────────────────────────────────┐
│                      Review & Edit UI                            │
│                                                                  │
│  [ Task List ]                                                   │
│  ┌──────────────────────────────────────────────────────────┐    │
│  │ ☑  [BACKEND] User Auth - Add OAuth2 endpoint             │    │
│  │    Type: [Story ▾]   Priority: [High ▾]   [Edit]  [✕]   │    │
│  └──────────────────────────────────────────────────────────┘    │
│  ┌──────────────────────────────────────────────────────────┐    │
│  │ ☑  [BACKEND-QA] User Auth - Testing    🔒               │    │
│  └──────────────────────────────────────────────────────────┘    │
│                                                                  │
│  [ + Add Task ]   [ Regenerate ]                                 │
│  [ Create Selected ]          [ Create All ]                     │
└──────────────────────────┬───────────────────────────────────────┘
                           ▼
┌──────────────────────────────────────────────────────────────────┐
│                       Output Layer                               │
│          Jira REST API (Atlassian API Token)                     │
│                → Created Issues with links                       │
└──────────────────────────────────────────────────────────────────┘
```

---

## Settings Screen

Persisted locally (e.g. `~/.jira-task-gen/config.json`). Sensitive tokens stored in OS keychain via `keytar`.

### Atlassian Section
| Field               | Description                                                          |
|---------------------|----------------------------------------------------------------------|
| Jira Base URL       | e.g. `https://your-org.atlassian.net`                               |
| Atlassian Email     | Account email tied to the API token                                 |
| Atlassian API Token | Generate at [id.atlassian.com](https://id.atlassian.com/manage-profile/security/api-tokens) |
| Default Project Key | e.g. `PROJ` — can be overridden per session                         |

### Bitbucket Section
| Field                | Description                                      |
|----------------------|--------------------------------------------------|
| Bitbucket Workspace  | e.g. `your-org`                                 |
| Bitbucket API Token  | Personal or workspace-scoped token              |

### Task Naming Section
| Field      | Description                                                       |
|------------|-------------------------------------------------------------------|
| Team Name  | Default prefix in task titles, e.g. `BACKEND`                    |
|            | QA task automatically uses `<team-name>-QA`                      |

### Validation
- `Test Connection` button for both Atlassian and Bitbucket — shows success/error inline before saving
- Tokens never displayed after saving (masked with `••••••••`)

---

## Task Title Convention

```
[<team-name>] <Epic-name> - <Task name>
```

**Examples:**
```
[BACKEND] User Auth Revamp - Add OAuth2 login endpoint
[BACKEND] User Auth Revamp - Migrate session tokens to JWT
[BACKEND-QA] User Auth Revamp - Testing
```

**Rules:**
- `team-name` is set in Settings and can be overridden per session in Pre-Processing Config
- `Epic-name` is entered before processing; if omitted, the format becomes `[BACKEND] Task name` (no dash)
- The **QA task** is always auto-generated as the final task:
  - Title locked to: `[<team-name>-QA] <Epic-name> - Testing`
  - Cannot be deleted or renamed (visually distinct with 🔒 badge)
  - Type fixed to `Task`, Priority fixed to `Medium`

---

## Modules

### 1. Input Connectors

| Connector   | Details                                                                                   |
|-------------|-------------------------------------------------------------------------------------------|
| Google Doc  | Google Docs REST API (OAuth 2.0). Support full doc or a specific heading/section.         |
| Jira Ticket | Jira REST API v3 (Atlassian API Token). Fetch description, acceptance criteria, comments. |
| Local File  | File picker. Support `.md`, `.txt`, `.docx`, `.pdf`. Extract plain text on load.          |

Each connector normalizes its output into a single **Requirement Text** string passed downstream.

---

### 2. Repository Context — Bitbucket + CLAUDE.md

This module is **optional** but significantly improves task accuracy by providing Claude with architectural context.

#### Flow

```
1. User opens "Select Repositories" panel
2. App calls Bitbucket REST API → lists all repos in the configured workspace
3. User selects one or more repos (multi-select with search/filter)
4. App fetches CLAUDE.md from the default branch of each selected repo
   Endpoint: GET /repositories/{workspace}/{slug}/src/{branch}/CLAUDE.md
5. CLAUDE.md content is cached locally, keyed by {workspace}/{slug}/{branch}
6. User can click "Re-read CLAUDE.md files" to force-refresh the entire cache
```

#### Cache Behavior

| Property        | Detail                                                                         |
|-----------------|--------------------------------------------------------------------------------|
| Storage         | Local JSON file in app data directory                                          |
| Cache key       | `{workspace}/{repo_slug}/{branch}`                                             |
| Invalidation    | Only on explicit "Re-read" — not auto-refreshed                                |
| Persistence     | Survives app restarts; selected repos and CLAUDE.md content persist            |
| UI indicators   | Repo name · Branch · Last-fetched timestamp · Status (✓ cached / ⚠ not found / ✕ error) |

#### Fallback
- If a repo has no `CLAUDE.md`, it is skipped with a warning in the UI
- Processing continues with whatever files were successfully loaded

#### Local Path Alternative
- User can point to a local directory instead of Bitbucket
- App reads `CLAUDE.md` from the root of that directory (no caching needed)

---

### 3. Processing Layer — Claude CLI

All AI processing is done by invoking the **locally installed Claude CLI** rather than calling the Anthropic API directly.

#### Invocation (Node.js)

```js
import { spawn } from 'child_process';

function runClaude(prompt: string): Promise<string> {
  return new Promise((resolve, reject) => {
    const proc = spawn('claude', ['--print'], { stdio: ['pipe', 'pipe', 'pipe'] });
    proc.stdin.write(prompt);
    proc.stdin.end();
    let output = '';
    proc.stdout.on('data', (d) => output += d.toString());
    proc.on('close', (code) => code === 0 ? resolve(output.trim()) : reject(new Error(`claude exited ${code}`)));
  });
}
```

#### Prompt Structure

```
You are a senior software engineer breaking requirements into Jira tasks.

## Repository Context
### repo-name-a
<CLAUDE.md content>

### repo-name-b
<CLAUDE.md content>

## Requirements
<Normalized requirement text from input connector>

## Instructions
- Break the requirements into independently implementable Jira tasks
- Do NOT include UI mockups, DB schemas, class diagrams, or detailed technical design
- Tasks describe WHAT to build, not HOW
- Do NOT add a QA task — it will be appended automatically by the tool
- Output ONLY a valid JSON array — no markdown fences, no explanation text

## Output Schema (per task)
[
  {
    "title": "<task name only — no team prefix or epic name, the tool adds those>",
    "type": "Story | Task | Bug",
    "priority": "Highest | High | Medium | Low",
    "summary": "<2-3 sentence description>",
    "acceptance_criteria": ["<short, verifiable criterion>"],
    "depends_on": [<0-based indices of tasks this depends on>]
  }
]
```

#### QA Task Auto-Append

After the CLI responds and the JSON is parsed, the app always appends:

```json
{
  "title": "Testing",
  "type": "Task",
  "priority": "Medium",
  "summary": "QA validation for all tasks delivered in this epic.",
  "acceptance_criteria": ["All tasks have been tested and verified by QA"],
  "depends_on": [/* indices of all other tasks */],
  "_locked": true
}
```

The `_locked` flag prevents deletion or title editing in the Review UI.

---

### 4. Review & Edit UI

#### Task Card

```
┌────────────────────────────────────────────────────────────────┐
│ ☑  [BACKEND] User Auth - Add OAuth2 login endpoint             │
│    Type: [Story ▾]   Priority: [High ▾]                        │
│    ─────────────────────────────────────────────────────────── │
│    Adds a new POST /auth/oauth2 endpoint that accepts...       │
│    ─────────────────────────────────────────────────────────── │
│    Acceptance Criteria:                                         │
│    • Endpoint returns JWT on valid OAuth2 code          [✕]    │
│    • Returns 401 on invalid or expired code             [✕]    │
│    [ + Add criterion ]                                          │
│                                                 [Edit] [Delete] │
└────────────────────────────────────────────────────────────────┘
```

QA task (locked):

```
┌────────────────────────────────────────────────────────────────┐
│ ☑  [BACKEND-QA] User Auth - Testing                 🔒 QA Task │
│    Type: Task   Priority: Medium                               │
│    QA validation for all tasks delivered in this epic.         │
└────────────────────────────────────────────────────────────────┘
```

#### Actions

| Action          | Description                                                          |
|-----------------|----------------------------------------------------------------------|
| Edit            | Inline edit of title suffix, type, priority, summary, criteria       |
| Delete          | Remove task (unavailable on QA task)                                 |
| Reorder         | Drag and drop (QA task pinned to bottom)                             |
| Add Task        | Insert a blank task manually                                         |
| Regenerate      | Re-run Claude CLI with optional extra instruction text               |
| Create Selected | Push only checked tasks to Jira                                      |
| Create All      | Push all tasks to Jira in order, respecting `depends_on` links       |

---

### 5. Jira Output

- **Auth:** Basic Auth header — `Authorization: Basic base64(email:api_token)`
- **Endpoint:** `POST /rest/api/3/issue`
- User selects **Project** and optionally an **Epic** before creating (Epic can be typed or searched)
- Tasks created sequentially; `depends_on` expressed as Jira issue links (`is blocked by`)
- After creation: each card shows the created Jira issue key + clickable link (e.g. `PROJ-42 ↗`)
- **Export option:** Save task list as `.json` locally without creating in Jira

---

## Tech Stack

| Layer           | Choice                                                            |
|-----------------|-------------------------------------------------------------------|
| UI + Shell      | React + TypeScript + Electron                                     |
| Processing      | Claude CLI via Node.js `child_process.spawn`                      |
| Google Docs     | Google Docs REST API (OAuth 2.0)                                  |
| Jira            | Jira REST API v3 (Atlassian API Token)                            |
| Bitbucket       | Bitbucket REST API 2.0 (API Token)                                |
| File Parsing    | `mammoth` (docx), `pdf-parse` (PDF)                               |
| Config Storage  | `electron-store` (JSON in `app.getPath('userData')`)              |
| Keychain        | `keytar` (OS keychain for API tokens)                             |
| State           | Zustand                                                           |

> **Why Electron?** Claude CLI invocation requires subprocess + filesystem access, whic
h Electron provides natively. It also makes local file input, config persistence, and keychain integration straightforward without a backend server.

---

## Phased Rollout

### Phase 1 — Core Loop (MVP)
- [ ] Settings screen: Atlassian token + email + base URL + project key
- [ ] Settings screen: Bitbucket workspace + token
- [ ] Settings screen: Team name
- [ ] Local file input (md, txt, docx, pdf)
- [ ] Bitbucket repo selector + CLAUDE.md fetch + local cache
- [ ] Pre-processing config: Epic name + team name override
- [ ] Claude CLI invocation + JSON parsing + error handling
- [ ] Task title formatting (`[team] Epic - Title`)
- [ ] QA task auto-append (locked)
- [ ] Review UI: edit, delete, reorder
- [ ] Create all tasks in Jira via API token

### Phase 2 — More Inputs
- [ ] Google Doc connector (full doc + heading/section selection)
- [ ] Jira ticket as input source (fetch via API token)
- [ ] Local path alternative for CLAUDE.md (no Bitbucket)
- [ ] Per-repo cache refresh UI
- [ ] Token test-connection buttons in Settings

### Phase 3 — UX Polish
- [ ] Create Selected (per-task creation with status)
- [ ] `depends_on` → Jira issue links after creation
- [ ] Export task list to JSON/CSV
- [ ] Regenerate with feedback prompt text field
- [ ] Epic auto-lookup from Jira (type-ahead search)

### Phase 4 — Advanced
- [ ] Save/load session (input + tasks + selected repos)
- [ ] Monorepo support (pick CLAUDE.md from sub-path within a repo)
- [ ] Multiple team profiles in settings

---

## Open Questions

1. Should the QA task allow editing its summary and acceptance criteria, while keeping the title locked?
2. Should "Re-read CLAUDE.md" refresh all cached repos at once, or allow per-repo selective refresh?
3. If Epic Name is omitted, what is the exact title format — `[BACKEND] Task name` or `[BACKEND] - Task name`?
4. Should `depends_on` be expressed as Jira issue links (`is blocked by`) or just noted in the task description?
5. Should the app check that `claude` CLI is installed and authenticated on first launch, and show a setup guide if not?
