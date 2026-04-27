from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QFormLayout,
    QLabel, QLineEdit, QPushButton, QGroupBox, QMessageBox,
    QRadioButton, QButtonGroup, QFileDialog, QStackedWidget,
    QCompleter,
)
from PySide6.QtCore import Signal, Qt, QStringListModel

from task_creator.models.types import SessionConfig
from task_creator.ui.widgets.repo_selector import RepoSelectorWidget


class PreProcessingPage(QWidget):
    session_ready = Signal(object)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._requirement_text = ""
        self._worker = None
        self._build_ui()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(12)

        title = QLabel("Pre-Processing")
        title.setStyleSheet("font-size: 16px; font-weight: bold;")
        layout.addWidget(title)

        form_group = QGroupBox("Session Details")
        form = QFormLayout(form_group)
        self._epic_name = QLineEdit()
        self._epic_name.setPlaceholderText("User Auth Revamp (optional)")
        self._epic_name.textChanged.connect(self._on_epic_text_changed)
        self._epic_completer_model = QStringListModel()
        self._epic_completer = QCompleter(self._epic_completer_model, self)
        self._epic_completer.setCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
        self._epic_completer.setFilterMode(Qt.MatchFlag.MatchContains)
        self._epic_name.setCompleter(self._epic_completer)
        self._team_name = QLineEdit()
        self._team_name.setPlaceholderText("BACKEND")
        form.addRow("Epic Name:", self._epic_name)
        form.addRow("Team Name:", self._team_name)
        layout.addWidget(form_group)

        # Repository context source selector
        repo_group = QGroupBox("Repository Context (optional)")
        repo_layout = QVBoxLayout(repo_group)

        # Radio buttons to choose mode
        mode_row = QHBoxLayout()
        self._mode_bitbucket = QRadioButton("Bitbucket API")
        self._mode_local = QRadioButton("Local Path")
        self._mode_bitbucket.setChecked(True)
        self._mode_group = QButtonGroup(self)
        self._mode_group.addButton(self._mode_bitbucket, 0)
        self._mode_group.addButton(self._mode_local, 1)
        self._mode_group.buttonClicked.connect(self._on_mode_changed)
        mode_row.addWidget(self._mode_bitbucket)
        mode_row.addWidget(self._mode_local)
        mode_row.addStretch()
        repo_layout.addLayout(mode_row)

        # Stacked widget: page 0 = Bitbucket, page 1 = Local path
        self._context_stack = QStackedWidget()

        # Page 0: Bitbucket repo selector
        bitbucket_page = QWidget()
        bb_layout = QVBoxLayout(bitbucket_page)
        bb_layout.setContentsMargins(0, 0, 0, 0)
        self._repo_selector = RepoSelectorWidget()
        bb_layout.addWidget(self._repo_selector)
        reread_row = QHBoxLayout()
        self._reread_btn = QPushButton("Re-read CLAUDE.md")
        self._reread_btn.clicked.connect(self._reread_claude_md)
        reread_row.addStretch()
        reread_row.addWidget(self._reread_btn)
        bb_layout.addLayout(reread_row)
        self._context_stack.addWidget(bitbucket_page)

        # Page 1: Local path
        local_page = QWidget()
        local_layout = QVBoxLayout(local_page)
        local_layout.setContentsMargins(0, 0, 0, 0)
        local_path_row = QHBoxLayout()
        self._local_path_edit = QLineEdit()
        self._local_path_edit.setPlaceholderText("Directory containing CLAUDE.md")
        local_browse_btn = QPushButton("Browse…")
        local_browse_btn.clicked.connect(self._browse_local_path)
        local_path_row.addWidget(self._local_path_edit, 1)
        local_path_row.addWidget(local_browse_btn)
        local_layout.addLayout(local_path_row)
        self._local_path_status = QLabel("")
        self._local_path_status.setWordWrap(True)
        local_layout.addWidget(self._local_path_status)
        local_layout.addStretch()
        self._context_stack.addWidget(local_page)

        repo_layout.addWidget(self._context_stack, 1)
        layout.addWidget(repo_group, 1)

        btn_row = QHBoxLayout()
        self._generate_btn = QPushButton("Generate Tasks →")
        self._generate_btn.setStyleSheet("font-size: 14px; padding: 8px 16px;")
        self._generate_btn.clicked.connect(self._generate)
        btn_row.addStretch()
        btn_row.addWidget(self._generate_btn)
        layout.addLayout(btn_row)

    def showEvent(self, event):
        super().showEvent(event)
        self._load_repos()
        from task_creator.config.settings import load_settings
        s = load_settings()
        if s.team_name and not self._team_name.text():
            self._team_name.setText(s.team_name)

    def set_requirement_text(self, text: str):
        self._requirement_text = text

    def _on_mode_changed(self):
        idx = self._mode_group.checkedId()
        self._context_stack.setCurrentIndex(idx)

    def _browse_local_path(self):
        directory = QFileDialog.getExistingDirectory(self, "Select directory with CLAUDE.md")
        if directory:
            self._local_path_edit.setText(directory)
            from pathlib import Path
            claude_md = Path(directory) / "CLAUDE.md"
            if claude_md.exists():
                self._local_path_status.setText(f"CLAUDE.md found ({claude_md.stat().st_size} bytes)")
                self._local_path_status.setStyleSheet("color: #2e7d32;")
            else:
                self._local_path_status.setText("CLAUDE.md not found in selected directory")
                self._local_path_status.setStyleSheet("color: #c62828;")

    def _load_repos(self):
        from task_creator.config.settings import load_settings
        from task_creator.config.secret_store import get_secret
        from task_creator.services.claude_md_cache import get_all
        from task_creator.models.types import RepoSummary

        s = load_settings()
        token = get_secret("bitbucket_token") or ""
        if not s.bitbucket_workspace or not token:
            cached = get_all()
            repos = []
            for key, entry in cached.items():
                parts = key.split("/")
                if len(parts) >= 3:
                    slug = parts[1]
                    branch = parts[2]
                    repos.append(RepoSummary(
                        slug=slug,
                        name=slug,
                        default_branch=branch,
                        cache_entry=entry,
                    ))
            self._repo_selector.set_repos(repos)
            return

        try:
            from task_creator.services.bitbucket_client import list_repos
            repos = list_repos(s.bitbucket_workspace, token)
            self._repo_selector.set_repos(repos, workspace=s.bitbucket_workspace)
        except Exception as e:
            QMessageBox.warning(self, "Bitbucket Error", f"Failed to load repos: {e}")

    def _reread_claude_md(self):
        from task_creator.config.settings import load_settings
        from task_creator.config.secret_store import get_secret
        from task_creator.workers.bitbucket_worker import BitbucketWorker

        s = load_settings()
        token = get_secret("bitbucket_token") or ""
        repos = [
            (r.slug, r.default_branch)
            for r in self._repo_selector._repos
        ]
        if not repos:
            return

        self._reread_btn.setEnabled(False)
        self._worker = BitbucketWorker(s.bitbucket_workspace, token, repos)
        self._worker.repo_fetched.connect(self._repo_selector.update_entry)
        self._worker.finished.connect(lambda _: self._reread_btn.setEnabled(True))
        self._worker.start()

    def _get_local_repo_context(self) -> list[tuple[str, str]]:
        """Read CLAUDE.md from the selected local directory. Returns [(name, content)]."""
        from pathlib import Path
        directory = self._local_path_edit.text().strip()
        if not directory:
            return []
        claude_md = Path(directory) / "CLAUDE.md"
        if not claude_md.exists():
            return []
        try:
            content = claude_md.read_text(encoding="utf-8")
            return [(Path(directory).name, content)]
        except OSError:
            return []

    def _on_epic_text_changed(self, text: str):
        if len(text) < 2:
            return
        try:
            from task_creator.config.settings import load_settings
            from task_creator.config.secret_store import get_secret
            import httpx, base64

            s = load_settings()
            token = get_secret("atlassian_token") or ""
            if not s.jira_base_url or not s.atlassian_email or not token:
                return

            creds = base64.b64encode(f"{s.atlassian_email}:{token}".encode()).decode()
            jql = f'issuetype=Epic AND project="{s.default_project_key}" AND summary~"{text}"'
            resp = httpx.get(
                f"{s.jira_base_url.rstrip('/')}/rest/api/3/issue",
                params={"jql": jql, "fields": "summary,key", "maxResults": 10},
                headers={"Authorization": f"Basic {creds}"},
                timeout=5,
            )
            if resp.status_code == 200:
                issues = resp.json().get("issues", [])
                suggestions = [
                    f"{i['fields']['summary']} ({i['key']})"
                    for i in issues
                ]
                self._epic_completer_model.setStringList(suggestions)
        except Exception:
            pass  # Epic lookup is best-effort; never block the user

    def _generate(self):
        if self._mode_group.checkedId() == 1:
            # Local path mode — pass context directly via session signal
            local_contexts = self._get_local_repo_context()
            session = SessionConfig(
                epic_name=self._epic_name.text().strip(),
                team_name=self._team_name.text().strip(),
                repo_context_keys=[],
            )
            session._local_repo_contexts = local_contexts  # type: ignore[attr-defined]
        else:
            session = SessionConfig(
                epic_name=self._epic_name.text().strip(),
                team_name=self._team_name.text().strip(),
                repo_context_keys=self._repo_selector.get_selected_keys(),
            )
        self.session_ready.emit(session)
