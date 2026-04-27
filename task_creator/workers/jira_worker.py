import logging

import httpx
from PySide6.QtCore import QThread, Signal

from task_creator.models.types import Task

logger = logging.getLogger(__name__)


class JiraWorker(QThread):
    task_created = Signal(str, str, str)
    task_failed = Signal(str, str)
    auth_failure = Signal()
    finished = Signal()

    def __init__(
        self,
        tasks: list[Task],
        base_url: str,
        email: str,
        token: str,
        project_key: str,
        team_name: str,
        epic_name: str,
        epic_key: str | None = None,
        parent=None,
    ):
        super().__init__(parent)
        self._tasks = tasks
        self._base_url = base_url
        self._email = email
        self._token = token
        self._project_key = project_key
        self._team_name = team_name
        self._epic_name = epic_name
        self._epic_key = epic_key

    def run(self):
        from task_creator.services.jira_client import create_issue, link_issues

        created: dict[str, str] = {}
        auth_failed = False

        for task in self._tasks:
            try:
                jira_key, jira_url = create_issue(
                    self._base_url,
                    self._email,
                    self._token,
                    self._project_key,
                    task,
                    self._team_name,
                    self._epic_name,
                    self._epic_key,
                )
                created[task.id] = jira_key
                self.task_created.emit(task.id, jira_key, jira_url)
            except httpx.HTTPStatusError as e:
                if e.response.status_code == 401:
                    auth_failed = True
                    self.auth_failure.emit()
                    break
                self.task_failed.emit(task.id, f"HTTP {e.response.status_code}")
            except Exception as e:
                self.task_failed.emit(task.id, str(e))

        if not auth_failed:
            for task in self._tasks:
                if task.id not in created:
                    continue
                blocker_key = created[task.id]
                for dep_id in task.depends_on:
                    blocked_key = created.get(dep_id)
                    if blocked_key:
                        try:
                            link_issues(
                                self._base_url,
                                self._email,
                                self._token,
                                blocker_key,
                                blocked_key,
                            )
                        except Exception as e:
                            logger.warning(f"Failed to link {blocker_key} → {blocked_key}: {e}")

        self.finished.emit()
