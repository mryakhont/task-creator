# Tasks: Jira Task Generator

**Input**: Design documents from `/specs/001-jira-task-generator/`
**Prerequisites**: plan.md ✓, planning.md (user stories) ✓, data-model.md ✓, contracts/ ✓, research.md ✓, quickstart.md ✓

**Tests**: Unit and integration tests are included in the Polish phase only (not per-story TDD — see Polish phase).

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, …)
- Include exact file paths in descriptions

## User Story Map

| ID  | Title                    | Priority | Source |
|-----|--------------------------|----------|--------|
| US1 | Settings Management      | P1       | planning.md Phase 1 |
| US2 | Local File Input         | P1       | planning.md Phase 1 |
| US3 | Bitbucket CLAUDE.md Context | P1    | planning.md Phase 1 |
| US4 | Claude CLI Task Generation | P1     | planning.md Phase 1 |
| US5 | Review & Edit Tasks      | P1       | planning.md Phase 1 |
| US6 | Jira Task Creation       | P1       | planning.md Phase 1 |
| US7 | Google Docs Input        | P2       | planning.md Phase 2 |
| US8 | Jira Ticket Input        | P2       | planning.md Phase 2 |
| US9 | UX Polish                | P3       | planning.md Phase 3 |

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Project initialization and package structure

- [X] T001 Create Python package directory structure: task_creator/, task_creator/config/, task_creator/services/, task_creator/ui/, task_creator/ui/pages/, task_creator/ui/widgets/, task_creator/workers/, task_creator/models/, tests/, tests/unit/, tests/integration/
- [X] T002 Create pyproject.toml at repo root with PySide6>=6.7, httpx>=0.27, keyring>=25, python-docx>=1.1, pdfplumber>=0.11, google-auth-oauthlib>=1.2, google-api-python-client>=2.130, platformdirs>=4.2 dependencies and pytest/pytest-qt dev deps per quickstart.md
- [X] T003 [P] Create .gitignore covering __pycache__/, *.pyc, .venv/, venv/, dist/, *.egg-info/, .DS_Store, *.tmp, .idea/, .vscode/, build/
- [X] T004 [P] Create tests/conftest.py with shared QApplication fixture (session-scoped) and tmp_settings_dir fixture that points platformdirs to a temp path

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Core data types and config layer that ALL user stories depend on

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T005 Define all dataclasses — Task, SessionConfig, LocalFileSource, GoogleDocSource, JiraTicketSource, InputSource (Union type), Settings, ClaudeMdCacheEntry, RepoSummary, and display_title() helper — in task_creator/models/types.py exactly as specified in data-model.md
- [X] T006 [P] Implement load_settings() and save_settings() in task_creator/config/settings.py: read/write JSON at platformdirs.user_data_dir("task-creator")/config.json, exclude all keyring-stored fields, default missing keys to Settings defaults
- [X] T007 [P] Implement set_secret(), get_secret(), delete_secret() in task_creator/config/secret_store.py using keyring with SERVICE = "task-creator"; delete_secret silently catches PasswordDeleteError per research.md R-02
- [X] T008 [P] Create __init__.py files for all packages: task_creator/, task_creator/config/, task_creator/services/, task_creator/ui/, task_creator/ui/pages/, task_creator/ui/widgets/, task_creator/workers/, task_creator/models/
- [X] T009 Create task_creator/main.py entry point: QApplication bootstrap, call check_claude_installed() and show QMessageBox.warning if not found, instantiate MainWindow, call window.show() and app.exec() per quickstart.md section 3
- [X] T010 Create task_creator/ui/main_window.py QMainWindow with QStackedWidget holding settings_page, input_page, pre_processing_page, review_page; implement navigate_to(page) slot and toolbar/menu to reach Settings from any page

**Checkpoint**: Foundation ready — all user story phases can begin

---

## Phase 3: User Story 1 — Settings Management (Priority: P1) 🎯 MVP

**Goal**: User can configure Atlassian, Bitbucket, and team settings, test connections, and have credentials securely persisted so the tool can authenticate against external services.

**Independent Test**: Launch app → open Settings → fill Jira/Bitbucket fields → click Test Connection → see success badge → restart app → verify fields still populated (token masked), keyring still holds token.

- [X] T011 [P] [US1] Implement test_connection(base_url, email, token) in task_creator/services/jira_client.py: httpx.get f"{base_url}/rest/api/3/myself" with Basic auth, return (True, None) on 200 or (False, error_msg) on any failure per service-api.md
- [X] T012 [P] [US1] Implement test_connection(workspace, token) in task_creator/services/bitbucket_client.py: httpx.get "https://api.bitbucket.org/2.0/user" with Authorization: Bearer header, return (True, None) or (False, error_msg) per service-api.md
- [X] T013 [P] [US1] Implement check_claude_installed() and build_prompt(requirement_text, repo_contexts, team_name) in task_creator/services/claude_cli.py: check_claude_installed uses shutil.which("claude"), return (bool, version_str|None); build_prompt assembles the full prompt per planning.md Prompt Structure section
- [X] T014 [US1] Implement task_creator/ui/widgets/connection_status.py: QLabel badge showing "Connected ✓" (green) / "Error: {msg}" (red) / "Not tested" (grey); expose update_status(success: bool, message: str) slot
- [X] T015 [US1] Implement task_creator/ui/pages/settings_page.py: QWidget form with Atlassian section (Jira Base URL, email, API token masked, project key), Bitbucket section (workspace, API token masked), Task Naming section (team name); each section has a connection_status.py badge and Test Connection QPushButton
- [X] T016 [US1] Wire settings_page.py Save button: call save_settings() for non-sensitive fields and set_secret() for atlassian_token and bitbucket_token in task_creator/config/; disable Save until at least Jira URL and email are non-empty
- [X] T017 [US1] Wire settings_page.py on-show load: call load_settings() to populate all non-sensitive fields, call get_secret() for each token and display "••••••••" placeholder if present, leave blank if not set
- [X] T018 [US1] Wire settings_page.py Test Connection buttons: call the appropriate service test_connection() (sync httpx call from main thread is acceptable here — these are one-off checks) and update the connection_status.py badge inline

**Checkpoint**: Settings page fully functional — credentials persist across restarts, test connection works

---

## Phase 4: User Story 2 — Local File Input (Priority: P1) 🎯 MVP

**Goal**: User can open a .md, .txt, .docx, or .pdf file from disk, see a text preview, and advance to pre-processing with the extracted requirement text.

**Independent Test**: Open input page → Local File tab → pick each file type → verify correct text appears in preview → click Continue → pre_processing_page receives non-empty requirement_text.

- [X] T019 [P] [US2] Implement parse_file(file_path: str) -> str in task_creator/services/file_parser.py: .md/.txt via pathlib.Path.read_text(encoding="utf-8"), .docx via python-docx joining paragraph.text, .pdf via pdfplumber joining page.extract_text(); raise ValueError for unsupported extensions, IOError if unreadable per service-api.md
- [X] T020 [US2] Implement task_creator/ui/pages/input_page.py with QTabWidget: Local File tab containing Browse button (QFileDialog with .md .txt .docx .pdf filter), selected file path label, QPlainTextEdit preview (read-only), and Continue QPushButton
- [X] T021 [US2] Wire input_page.py Browse button to call parse_file() on selected path and populate the preview QPlainTextEdit; show QMessageBox on ValueError or IOError
- [X] T022 [US2] Wire input_page.py Continue button to emit requirement_text_ready(str) signal and trigger main_window.py navigation to pre_processing_page, passing requirement_text

**Checkpoint**: Local file input fully functional — any supported file type loads and advances the workflow

---

## Phase 5: User Story 3 — Bitbucket CLAUDE.md Context (Priority: P1) 🎯 MVP

**Goal**: User can select Bitbucket repos, fetch their CLAUDE.md files (with status indicators), and have the cache persist across sessions so repo context is available for task generation.

**Independent Test**: Open pre-processing page → repo selector lists repos from Bitbucket API → select two repos → click Re-read → status indicators update to ✓ / ⚠ / ✕ → restart app → repos still show cached status with timestamp.

- [X] T023 [P] [US3] Implement get_cached(), save_entries(), get_all(), clear() in task_creator/services/claude_md_cache.py: read/write the claude_md_cache dict in config.json via load_settings/save_settings pattern; cache key is "{workspace}/{repo_slug}/{branch}" per data-model.md
- [X] T024 [P] [US3] Implement list_repos(workspace, token) and fetch_claude_md(workspace, token, repo_slug, branch) in task_creator/services/bitbucket_client.py: list_repos paginates GET /2.0/repositories/{workspace}?pagelen=100 returning list[RepoSummary] with cache_entry populated from claude_md_cache.get_cached(); fetch_claude_md never raises, returns ClaudeMdCacheEntry with status ok/not-found/error per service-api.md and research.md R-06
- [X] T025 [US3] Implement task_creator/workers/bitbucket_worker.py QThread: accepts list of (repo_slug, branch) tuples, calls fetch_claude_md() for each, emits repo_fetched(ClaudeMdCacheEntry) per repo and finished(list[ClaudeMdCacheEntry]) when done; calls save_entries() on finished per service-api.md
- [X] T026 [US3] Implement task_creator/ui/widgets/repo_selector.py: QListWidget with multi-select, QLineEdit search/filter above list; each item shows repo name, branch, last-fetched timestamp, and status icon (✓ cached / ⚠ not-found / ✕ error); expose get_selected_keys() -> list[str] returning cache keys of checked repos
- [X] T027 [US3] Implement task_creator/ui/pages/pre_processing_page.py: QWidget with epic_name QLineEdit, team_name QLineEdit (pre-populated from settings), embedded repo_selector.py widget, Re-read CLAUDE.md QPushButton, and Generate QPushButton
- [X] T028 [US3] Wire pre_processing_page.py Re-read button to start BitbucketWorker for all currently listed repos; connect repo_fetched signal to update repo_selector.py item status in real time; disable Re-read button while worker is running
- [X] T029 [US3] Wire pre_processing_page.py on-show: call list_repos() (in a BitbucketWorker or sync) to populate repo_selector.py, merging live repo list with cached entries from claude_md_cache.get_all()
- [X] T030 [US3] Wire pre_processing_page.py Generate button to assemble SessionConfig(epic_name, team_name, input_source, repo_context_keys) and emit session_ready(SessionConfig) signal to main_window.py

**Checkpoint**: Bitbucket context fully functional — repos listed, CLAUDE.md fetched and cached, SessionConfig assembled

---

## Phase 6: User Story 4 — Claude CLI Task Generation (Priority: P1) 🎯 MVP

**Goal**: User can trigger Claude CLI to generate a structured list of Jira tasks from the loaded requirements and repo context, with streaming progress visible in the UI, and a QA task auto-appended on completion.

**Independent Test**: Provide requirement text + optional repo context → click Generate → see streaming lines appear in UI → on completion, list[Task] is populated including a locked QA task as final item → on Claude CLI not-on-PATH, startup warning is shown.

- [X] T031 [P] [US4] Implement task_creator/workers/claude_worker.py QThread: accepts prompt str, runs subprocess.Popen(["claude","--print"], stdin=PIPE, stdout=PIPE, stderr=PIPE, text=True), streams stdout lines via chunk_received(str) signal, emits finished(str) on returncode==0, emits error(str) with stderr on non-zero per research.md R-03 and R-07
- [X] T032 [US4] Implement JSON parsing logic in task_creator/ui/main_window.py on ClaudeWorker.finished signal: json.loads the output into list[dict], convert each dict to Task dataclass, append the locked QA Task (title="Testing", type="Task", priority="Medium", locked=True, depends_on=[all other task ids]) per planning.md QA Task Auto-Append section
- [X] T033 [US4] Add streaming output QPlainTextEdit panel to task_creator/ui/pages/review_page.py shown during generation (hidden after tasks are displayed); connect ClaudeWorker.chunk_received to append text to this panel
- [X] T034 [US4] Handle json.JSONDecodeError in main_window.py parsing: show QMessageBox with raw output and offer Retry (re-run worker) and Manual Add options
- [X] T035 [US4] Handle ClaudeWorker.error signal in main_window.py: show QMessageBox with stderr content and Stop/Retry buttons; log the error
- [X] T036 [US4] Wire main_window.py on session_ready signal from pre_processing_page: retrieve repo CLAUDE.md content from claude_md_cache for repo_context_keys, call build_prompt(), start ClaudeWorker, navigate to review_page

**Checkpoint**: End-to-end generation works — requirements + context → Claude CLI → list[Task] in review page

---

## Phase 7: User Story 5 — Review & Edit Tasks (Priority: P1) 🎯 MVP

**Goal**: User can see all generated tasks as interactive cards, edit task fields inline, delete unwanted tasks, reorder by drag-and-drop, and add new tasks manually — with the QA task locked at the bottom.

**Independent Test**: Populate review page with 3 tasks + QA task → edit title/type/priority/summary/criteria on task 1 → delete task 2 → drag task 3 above task 1 → click Add Task → verify QA card has no Delete/Edit buttons and stays at bottom.

- [X] T037 [P] [US5] Implement task_creator/ui/widgets/task_card.py QWidget: displays checkbox, display_title (computed), QComboBox for type, QComboBox for priority, summary QLabel, acceptance criteria QListWidget with Add/Delete-criterion buttons, Edit QPushButton (opens inline edit mode), Delete QPushButton; locked card shows 🔒 badge, hides Delete, disables type/priority combos
- [X] T038 [US5] Implement task_creator/ui/pages/review_page.py: QScrollArea with a QVBoxLayout of task_card.py widgets; instantiate cards from list[Task] received from main_window.py; expose get_current_tasks() -> list[Task] that collects current state from all cards
- [X] T039 [US5] Implement drag-and-drop reordering in review_page.py using QListWidget with DragDropMode.InternalMove or manual mouseMoveEvent; ensure QA task_card is always re-appended to bottom after any reorder operation
- [X] T040 [US5] Implement inline editing mode in task_card.py: clicking Edit switches QLabels to QLineEdit/QTextEdit; clicking Save commits changes back to the underlying Task object and exits edit mode
- [X] T041 [US5] Implement Delete action on task_card.py: show QMessageBox confirm dialog, then remove card from review_page.py layout and update internal task list; button is hidden/disabled on locked QA card
- [X] T042 [US5] Implement Add Task button in review_page.py: insert a blank task_card.py (with a new Task() with default values) immediately above the QA task card

**Checkpoint**: Review page fully functional — tasks editable, reorderable, deletable, addable

---

## Phase 8: User Story 6 — Jira Task Creation (Priority: P1) 🎯 MVP

**Goal**: User can bulk-create all (or selected) reviewed tasks in Jira sequentially, see per-task creation status on each card (with clickable Jira key link), and have dependency links created after all tasks are made.

**Independent Test**: Review page with 3 tasks (task 2 depends_on task 1) → click Create All → verify Jira API called sequentially → each card shows PROJ-N ↗ link → verify issueLink API called for the dependency → verify 401 stops all creation with Settings prompt.

- [X] T043 [P] [US6] Implement build_adf_description(summary, criteria) and create_issue(base_url, email, token, project_key, task, team_name, epic_name, epic_key) in task_creator/services/jira_client.py: POST /rest/api/3/issue with ADF description per jira-payload.md; return (jira_key, jira_url); raise httpx.HTTPStatusError on 4xx/5xx
- [X] T044 [P] [US6] Implement link_issues(base_url, email, token, blocker_key, blocked_key) in task_creator/services/jira_client.py: POST /rest/api/3/issueLink with type Blocks; log warning and return silently if link type not found (404) per jira-payload.md error handling
- [X] T045 [US6] Implement task_creator/workers/jira_worker.py QThread: accepts list[Task] + credentials + project_key + team_name + epic_name + epic_key; calls create_issue() sequentially; emits task_created(task_id, jira_key, jira_url) per success and task_failed(task_id, error) per failure; after all created, calls link_issues() for all depends_on pairs; emits finished()
- [X] T046 [US6] Handle 401 in jira_worker.py: emit error("auth_failure") signal to stop all remaining creation and surface a QMessageBox in review_page.py prompting user to check Settings
- [X] T047 [US6] Add Create All QPushButton and Create Selected QPushButton to task_creator/ui/pages/review_page.py; Create Selected collects only tasks whose checkbox is checked; both launch jira_worker.py with appropriate task list
- [X] T048 [US6] Wire task_created signal to task_card.py: update card to show jira_key as clickable QLabel (using QDesktopServices.openUrl on click) and visually mark card as created (e.g. green border)
- [X] T049 [US6] Wire task_failed signal to task_card.py: show error message below task title on the card; mark card with red border; do not block remaining tasks unless 401

**Checkpoint**: Full MVP loop complete — local file → Claude CLI → review → create in Jira

---

## Phase 9: User Story 7 — Google Docs Input (Priority: P2)

**Goal**: User can authenticate with Google OAuth2, load requirements from a Google Doc (full or by heading section), and advance to pre-processing.

**Independent Test**: Open input page → Google Doc tab → click Connect → browser opens OAuth consent → after auth, Doc ID field enabled → enter doc ID + optional section → click Fetch → preview shows extracted text → Continue works.

- [X] T050 [P] [US7] Implement get_auth_url(), exchange_code(), fetch_doc(), is_connected(), disconnect() in task_creator/services/google_docs_client.py: OAuth2 PKCE loopback flow on a random port via google-auth-oauthlib; refresh_token stored in keyring; fetch_doc uses google-api-python-client Docs API with Documents.readonly scope; section filtering extracts text under matching heading per service-api.md and research.md R-05
- [X] T051 [P] [US7] Add google_client_id and google_client_secret fields to Settings dataclass in task_creator/models/types.py and to save_settings()/load_settings() in task_creator/config/settings.py (non-sensitive fields only)
- [X] T052 [US7] Add Google Doc tab to task_creator/ui/pages/input_page.py: Connect button (calls get_auth_url() + opens browser + starts loopback server), Disconnect button, doc ID QLineEdit, optional section QLineEdit, Fetch QPushButton, QPlainTextEdit preview
- [X] T053 [US7] Add Google OAuth section to task_creator/ui/pages/settings_page.py: Client ID and Client Secret QLineEdit fields, Connect/Disconnect status label and button, saved via save_settings()
- [X] T054 [US7] Implement OAuth2 loopback callback server in input_page.py Google Doc tab: after browser redirect, http.server captures ?code=, calls exchange_code(), stores refresh_token via set_secret(), updates Connect button to show authenticated state
- [X] T055 [US7] Wire Google Doc Fetch button in input_page.py to call google_docs_client.fetch_doc() with stored refresh_token; populate preview; show re-auth QMessageBox on google.auth.exceptions.RefreshError
- [X] T056 [US7] Wire Google Doc Continue button to emit requirement_text_ready with extracted text and navigate to pre_processing_page

**Checkpoint**: Google Docs input functional — OAuth flow works, doc text extracted and passed to generation

---

## Phase 10: User Story 8 — Jira Ticket Input (Priority: P2)

**Goal**: User can enter a Jira issue key, fetch its description and comments, and use it as requirement text for task generation.

**Independent Test**: Open input page → Jira Ticket tab → enter valid issue key → click Fetch → preview shows combined description + comments text → Continue works; enter invalid key → see 404 error inline.

- [X] T057 [P] [US8] Implement fetch_issue(base_url, email, token, issue_key) -> str in task_creator/services/jira_client.py: GET /rest/api/3/issue/{key}?fields=summary,description,comment; extract description text from ADF and comments[].body; concatenate into single requirement string; raise httpx.HTTPStatusError on 404/401
- [X] T058 [US8] Add Jira Ticket tab to task_creator/ui/pages/input_page.py: QLineEdit for issue key (e.g. PROJ-123), Fetch QPushButton, QPlainTextEdit preview; show inline error label on 404 (not found) or 401 (check Settings)
- [X] T059 [US8] Wire Jira Ticket Fetch button to call jira_client.fetch_issue() using credentials from load_settings()/get_secret() and populate preview text
- [X] T060 [US8] Wire Jira Ticket Continue button to emit requirement_text_ready with fetched text and navigate to pre_processing_page

**Checkpoint**: Jira ticket input functional — issue description + comments loaded as requirement text

---

## Phase 11: User Story 9 — UX Polish (Priority: P3)

**Goal**: User has export-to-JSON, regenerate-with-feedback, Create Selected, local CLAUDE.md path, and epic auto-lookup capabilities for a polished workflow.

**Independent Test**: Each feature independently verifiable — export produces valid JSON file; regenerate re-runs Claude with augmented prompt; Create Selected only submits checked tasks; local path loads CLAUDE.md without Bitbucket; epic lookup shows type-ahead suggestions.

- [X] T061 [P] [US9] Implement Export to JSON button in task_creator/ui/pages/review_page.py: QFileDialog save .json, serialize get_current_tasks() to JSON array using dataclasses.asdict(), write to chosen path
- [X] T062 [P] [US9] Implement Regenerate with feedback in review_page.py: add QTextEdit for extra instruction text above Generate button; on Regenerate click, call build_prompt() with original requirement_text + repo contexts + extra_instruction appended, start new ClaudeWorker, replace task list on new finished signal
- [X] T063 [P] [US9] Implement local CLAUDE.md path alternative in task_creator/ui/pages/pre_processing_page.py: QRadioButton to toggle between Bitbucket API mode and Local Path mode; Local Path mode shows QLineEdit + Browse button (QFileDialog directory picker) that reads CLAUDE.md from selected dir root without caching
- [X] T064 [US9] Implement epic auto-lookup QCompleter in task_creator/ui/pages/pre_processing_page.py epic_name field: on text change (min 2 chars), query GET /rest/api/3/issue?jql=issuetype=Epic+AND+project={project_key}+AND+summary~"{text}" and populate completer with matching epic summaries and keys
- [X] T065 [US9] Add per-repo Re-read button in task_creator/ui/widgets/repo_selector.py list item actions: clicking re-reads only that repo's CLAUDE.md via a single-repo BitbucketWorker and updates the item's status indicator

**Checkpoint**: All P3 UX features functional

---

## Phase 12: Polish & Cross-Cutting Concerns

**Purpose**: Unit tests, integration tests, packaging

- [X] T066 [P] Write unit tests for parse_file() in tests/unit/test_file_parser.py: test each supported extension (.md, .txt, .docx, .pdf), test ValueError on .xyz, test IOError on missing file
- [X] T067 [P] Write unit tests for build_prompt() and check_claude_installed() in tests/unit/test_claude_cli.py: test prompt structure includes repo contexts in correct order, test check returns (True, version) when claude is on PATH
- [X] T068 [P] Write unit tests for claude_md_cache.py functions in tests/unit/test_claude_md_cache.py: test save/get/get_all/clear round-trip using tmp_settings_dir fixture
- [X] T069 [P] Write integration tests for jira_client.py in tests/integration/test_jira_client.py using httpx.MockTransport: test create_issue returns correct (key, url), test link_issues silent on 404, test 401 raises HTTPStatusError
- [X] T070 [P] Write integration tests for bitbucket_client.py in tests/integration/test_bitbucket_client.py using httpx.MockTransport: test list_repos paginates correctly, test fetch_claude_md returns ok/not-found/error entries without raising
- [X] T071 Create PyInstaller spec file (task_creator.spec) for one-file windowed builds targeting macOS (.app) and Windows (.exe) per quickstart.md section 7; include PySide6 Qt platform plugins in hiddenimports

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies — start immediately
- **Foundational (Phase 2)**: Depends on Phase 1 — BLOCKS all user stories
- **US1–US6 (Phases 3–8)**: All depend on Phase 2; US2–US6 should follow US1 sequentially for MVP
- **US7–US8 (Phases 9–10)**: Depend on Phase 2 + Phase 4 (US7/US8 extend input_page.py); can be parallel with each other
- **US9 (Phase 11)**: Depends on US5 and US6 being complete (extends review_page.py and pre_processing_page.py)
- **Polish (Phase 12)**: Depends on all implementation phases

### User Story Dependencies

- **US1 (P1)**: Foundational → US1 (no story deps)
- **US2 (P1)**: Foundational → US2 (no story deps, but Continue wires to pre_processing_page built in US3)
- **US3 (P1)**: Foundational → US3 (no story deps)
- **US4 (P1)**: Foundational + US3 → US4 (needs SessionConfig from pre_processing_page)
- **US5 (P1)**: Foundational + US4 → US5 (needs list[Task] output from generation)
- **US6 (P1)**: Foundational + US5 → US6 (needs review_page task list)
- **US7 (P2)**: Foundational + US2 → US7 (extends input_page.py)
- **US8 (P2)**: Foundational + US1 + US2 → US8 (extends input_page.py, needs jira_client)
- **US9 (P3)**: US5 + US6 + US3 → US9 (extends review_page and pre_processing_page)

### Within Each User Story

- Models and data types before services
- Services before workers
- Workers before UI that drives them
- Commit after each completed task

### Parallel Opportunities

- Within Phase 1: T003, T004 can run in parallel
- Within Phase 2: T006, T007, T008 can run in parallel after T005
- Within US1 (Phase 3): T011, T012, T013 can run in parallel
- Within US2 (Phase 4): T019 can run in parallel with T020
- Within US3 (Phase 5): T023, T024 can run in parallel
- Within US6 (Phase 8): T043, T044 can run in parallel
- Within Polish (Phase 12): T066–T070 can all run in parallel

---

## Parallel Example: US1 (Settings Management)

```
# Launch these three in parallel:
Task T011: Implement jira_client.test_connection() in task_creator/services/jira_client.py
Task T012: Implement bitbucket_client.test_connection() in task_creator/services/bitbucket_client.py
Task T013: Implement claude_cli.check_claude_installed() + build_prompt() in task_creator/services/claude_cli.py

# Then sequentially:
Task T014: Implement connection_status.py widget
Task T015: Implement settings_page.py form
Task T016: Wire Save
Task T017: Wire Load
Task T018: Wire Test Connection buttons
```

---

## Implementation Strategy

### MVP First (US1–US6 only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational
3. Complete Phase 3: US1 — Settings
4. Complete Phase 4: US2 — Local File Input
5. Complete Phase 5: US3 — Bitbucket Context
6. Complete Phase 6: US4 — Claude CLI Generation
7. Complete Phase 7: US5 — Review & Edit
8. Complete Phase 8: US6 — Jira Creation
9. **STOP and VALIDATE**: Full end-to-end loop with local file input
10. Deploy/share MVP build

### Incremental Delivery

- MVP (US1–US6) → Full core loop working
- Add US7 → Google Docs input without breaking local file
- Add US8 → Jira ticket input without breaking other inputs
- Add US9 → UX polish on top of working foundation
- Add Polish → Tests and packaging

---

## Notes

- [P] tasks touch different files — no shared-state conflicts
- [Story] label maps each task to its user story for traceability
- Each user story phase ends with a working, independently testable increment
- Tokens are NEVER logged or written to disk — always via keyring
- Tests use pytest-qt qtbot fixture; run with `pytest`
- No Anthropic SDK — Claude is invoked exclusively via `subprocess.Popen(["claude","--print"])`
