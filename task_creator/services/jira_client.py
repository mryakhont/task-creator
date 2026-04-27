import base64
import logging

import httpx

from task_creator.models.types import Task

logger = logging.getLogger(__name__)


def _auth_header(email: str, token: str) -> dict:
    creds = base64.b64encode(f"{email}:{token}".encode()).decode()
    return {"Authorization": f"Basic {creds}"}


def test_connection(base_url: str, email: str, token: str) -> tuple[bool, str | None]:
    try:
        resp = httpx.get(
            f"{base_url.rstrip('/')}/rest/api/3/myself",
            headers=_auth_header(email, token),
            timeout=10,
        )
        resp.raise_for_status()
        return True, None
    except httpx.HTTPStatusError as e:
        return False, f"HTTP {e.response.status_code}: {e.response.text[:200]}"
    except Exception as e:
        return False, str(e)


def build_adf_description(summary: str, criteria: list[str]) -> dict:
    content = [
        {"type": "paragraph", "content": [{"type": "text", "text": summary}]},
    ]
    if criteria:
        content.append({
            "type": "heading",
            "attrs": {"level": 3},
            "content": [{"type": "text", "text": "Acceptance Criteria"}],
        })
        content.append({
            "type": "bulletList",
            "content": [
                {"type": "listItem", "content": [
                    {"type": "paragraph", "content": [{"type": "text", "text": c}]}
                ]}
                for c in criteria
            ],
        })
    return {"type": "doc", "version": 1, "content": content}


def create_issue(
    base_url: str,
    email: str,
    token: str,
    project_key: str,
    task: Task,
    team_name: str,
    epic_name: str,
    epic_key: str | None = None,
) -> tuple[str, str]:
    from task_creator.models.types import display_title
    summary = display_title(task, team_name, epic_name)
    payload = {
        "fields": {
            "project": {"key": project_key},
            "summary": summary,
            "issuetype": {"name": task.type},
            "priority": {"name": task.priority},
            "description": build_adf_description(task.summary, task.acceptance_criteria),
        }
    }
    resp = httpx.post(
        f"{base_url.rstrip('/')}/rest/api/3/issue",
        json=payload,
        headers={**_auth_header(email, token), "Content-Type": "application/json"},
        timeout=30,
    )
    resp.raise_for_status()
    data = resp.json()
    jira_key = data["key"]
    jira_url = f"{base_url.rstrip('/')}/browse/{jira_key}"
    return jira_key, jira_url


def link_issues(
    base_url: str,
    email: str,
    token: str,
    blocker_key: str,
    blocked_key: str,
) -> None:
    payload = {
        "type": {"name": "Blocks"},
        "inwardIssue": {"key": blocker_key},
        "outwardIssue": {"key": blocked_key},
    }
    try:
        resp = httpx.post(
            f"{base_url.rstrip('/')}/rest/api/3/issueLink",
            json=payload,
            headers={**_auth_header(email, token), "Content-Type": "application/json"},
            timeout=30,
        )
        resp.raise_for_status()
    except httpx.HTTPStatusError as e:
        if e.response.status_code == 404:
            logger.warning("Blocks link type not found in Jira instance — skipping")
        else:
            raise


def fetch_issue(base_url: str, email: str, token: str, issue_key: str) -> str:
    resp = httpx.get(
        f"{base_url.rstrip('/')}/rest/api/3/issue/{issue_key}?fields=summary,description,comment",
        headers=_auth_header(email, token),
        timeout=15,
    )
    resp.raise_for_status()
    data = resp.json()
    fields = data.get("fields", {})
    parts = []
    desc = fields.get("description")
    if desc:
        parts.append(_extract_adf_text(desc))
    for comment in (fields.get("comment") or {}).get("comments", []):
        body = comment.get("body")
        if body:
            parts.append(_extract_adf_text(body))
    return "\n\n".join(parts)


def _extract_adf_text(node: dict) -> str:
    if node.get("type") == "text":
        return node.get("text", "")
    parts = []
    for child in node.get("content", []):
        parts.append(_extract_adf_text(child))
    return " ".join(p for p in parts if p)
