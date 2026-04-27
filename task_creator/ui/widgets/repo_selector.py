from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QListWidget, QListWidgetItem,
    QLineEdit, QLabel, QPushButton,
)
from PySide6.QtCore import Qt, Signal

from task_creator.models.types import ClaudeMdCacheEntry, RepoSummary


_STATUS_ICONS = {
    "ok": "✓",
    "not-found": "⚠",
    "error": "✕",
}


def _status_text(repo: RepoSummary) -> str:
    icon = ""
    ts = ""
    if repo.cache_entry:
        icon = _STATUS_ICONS.get(repo.cache_entry.status, "")
        ts = f"  [{repo.cache_entry.fetched_at[:10] if repo.cache_entry.fetched_at else ''}]"
    return f"{icon}  {repo.name} ({repo.default_branch}){ts}"


class _RepoItemWidget(QWidget):
    """Row widget: status label + repo name + per-repo Re-read button."""

    reread_requested = Signal(str, str)  # (slug, branch)

    def __init__(self, repo: RepoSummary, parent=None):
        super().__init__(parent)
        self._repo = repo
        self._build_ui()

    def _build_ui(self):
        layout = QHBoxLayout(self)
        layout.setContentsMargins(4, 2, 4, 2)

        self._label = QLabel(_status_text(self._repo))
        self._label.setWordWrap(False)
        layout.addWidget(self._label, 1)

        btn = QPushButton("Re-read")
        btn.setFixedWidth(70)
        btn.setFlat(True)
        btn.clicked.connect(lambda: self.reread_requested.emit(self._repo.slug, self._repo.default_branch))
        layout.addWidget(btn)

    def update_entry(self, entry: ClaudeMdCacheEntry):
        self._repo.cache_entry = entry
        self._label.setText(_status_text(self._repo))


class RepoSelectorWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._repos: list[RepoSummary] = []
        self._workspace: str = ""
        self._item_widgets: dict[str, _RepoItemWidget] = {}  # slug -> widget
        self._build_ui()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(6)

        self._search = QLineEdit()
        self._search.setPlaceholderText("Filter repos…")
        self._search.textChanged.connect(self._filter)
        layout.addWidget(self._search)

        self._list = QListWidget()
        self._list.setSelectionMode(QListWidget.SelectionMode.MultiSelection)
        layout.addWidget(self._list, 1)

    def set_repos(self, repos: list[RepoSummary], workspace: str = ""):
        self._repos = repos
        self._workspace = workspace
        self._render(repos)

    def _render(self, repos: list[RepoSummary]):
        self._list.clear()
        self._item_widgets.clear()
        for repo in repos:
            item = QListWidgetItem(self._list)
            widget = _RepoItemWidget(repo)
            widget.reread_requested.connect(self._on_reread_single)
            item.setSizeHint(widget.sizeHint())
            item.setData(Qt.ItemDataRole.UserRole, repo.slug)
            if repo.is_selected:
                item.setSelected(True)
            self._list.addItem(item)
            self._list.setItemWidget(item, widget)
            self._item_widgets[repo.slug] = widget

    def _filter(self, text: str):
        text = text.lower()
        filtered = [r for r in self._repos if text in r.name.lower() or text in r.slug.lower()]
        self._render(filtered)

    def update_entry(self, entry: ClaudeMdCacheEntry):
        widget = self._item_widgets.get(entry.repo_slug)
        if widget:
            widget.update_entry(entry)
        for repo in self._repos:
            if repo.slug == entry.repo_slug:
                repo.cache_entry = entry
                break

    def get_selected_keys(self) -> list[str]:
        keys = []
        for item in self._list.selectedItems():
            slug = item.data(Qt.ItemDataRole.UserRole)
            for repo in self._repos:
                if repo.slug == slug:
                    if repo.cache_entry:
                        keys.append(repo.cache_entry.cache_key)
                    elif self._workspace:
                        keys.append(f"{self._workspace}/{repo.slug}/{repo.default_branch}")
                    break
        return keys

    def _on_reread_single(self, slug: str, branch: str):
        from task_creator.config.settings import load_settings
        from task_creator.config.secret_store import get_secret
        from task_creator.workers.bitbucket_worker import BitbucketWorker

        s = load_settings()
        workspace = self._workspace or s.bitbucket_workspace
        token = get_secret("bitbucket_token") or ""
        if not workspace or not token:
            return

        worker = BitbucketWorker(workspace, token, [(slug, branch)])
        worker.repo_fetched.connect(self.update_entry)
        worker.start()
        self._single_workers = getattr(self, "_single_workers", [])
        self._single_workers.append(worker)
