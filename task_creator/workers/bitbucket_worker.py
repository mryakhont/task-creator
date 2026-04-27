from PySide6.QtCore import QThread, Signal

from task_creator.models.types import ClaudeMdCacheEntry


class BitbucketWorker(QThread):
    repo_fetched = Signal(object)
    finished = Signal(list)

    def __init__(self, workspace: str, token: str, repos: list[tuple[str, str]], parent=None):
        super().__init__(parent)
        self._workspace = workspace
        self._token = token
        self._repos = repos

    def run(self):
        from task_creator.services.bitbucket_client import fetch_claude_md
        from task_creator.services.claude_md_cache import save_entries

        entries: list[ClaudeMdCacheEntry] = []
        for slug, branch in self._repos:
            entry = fetch_claude_md(self._workspace, self._token, slug, branch)
            entries.append(entry)
            self.repo_fetched.emit(entry)

        save_entries(entries)
        self.finished.emit(entries)
