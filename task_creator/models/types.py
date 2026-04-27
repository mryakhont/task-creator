from dataclasses import dataclass, field
from typing import Literal, Union
import uuid


@dataclass
class Task:
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    title: str = ""
    type: Literal["Story", "Task", "Bug"] = "Story"
    priority: Literal["Highest", "High", "Medium", "Low"] = "Medium"
    summary: str = ""
    acceptance_criteria: list[str] = field(default_factory=list)
    depends_on: list[str] = field(default_factory=list)
    locked: bool = False
    jira_key: str | None = None
    jira_url: str | None = None


def display_title(task: Task, team_name: str, epic_name: str) -> str:
    prefix = f"{team_name}-QA" if task.locked else team_name
    base = f"[{prefix}] "
    if epic_name:
        base += f"{epic_name} - "
    base += task.title
    return base


@dataclass
class SessionConfig:
    epic_name: str = ""
    team_name: str = ""
    input_source: "InputSource | None" = None
    repo_context_keys: list[str] = field(default_factory=list)


@dataclass
class LocalFileSource:
    kind: Literal["local-file"] = "local-file"
    file_path: str = ""
    file_name: str = ""


@dataclass
class GoogleDocSource:
    kind: Literal["google-doc"] = "google-doc"
    doc_id: str = ""
    title: str = ""
    section: str | None = None


@dataclass
class JiraTicketSource:
    kind: Literal["jira-ticket"] = "jira-ticket"
    issue_key: str = ""
    summary: str = ""


InputSource = Union[LocalFileSource, GoogleDocSource, JiraTicketSource]


@dataclass
class Settings:
    jira_base_url: str = ""
    atlassian_email: str = ""
    default_project_key: str = ""
    bitbucket_workspace: str = ""
    team_name: str = ""
    google_client_id: str = ""
    google_client_secret: str = ""


@dataclass
class ClaudeMdCacheEntry:
    cache_key: str = ""
    repo_slug: str = ""
    branch: str = ""
    content: str = ""
    fetched_at: str = ""
    status: Literal["ok", "not-found", "error"] = "ok"
    error_message: str | None = None


@dataclass
class RepoSummary:
    slug: str = ""
    name: str = ""
    default_branch: str = "main"
    is_selected: bool = False
    cache_entry: ClaudeMdCacheEntry | None = None
