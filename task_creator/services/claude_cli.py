import shutil
import subprocess


def check_claude_installed() -> tuple[bool, str | None]:
    if shutil.which("claude") is None:
        return False, None
    try:
        result = subprocess.run(
            ["claude", "--version"],
            capture_output=True,
            text=True,
            timeout=5,
        )
        version = result.stdout.strip() or result.stderr.strip() or "unknown"
        return True, version
    except Exception:
        return False, None


def build_prompt(
    requirement_text: str,
    repo_contexts: list[tuple[str, str]],
    team_name: str,
) -> str:
    parts = []

    if repo_contexts:
        parts.append("# Repository Context\n")
        for repo_name, content in repo_contexts:
            parts.append(f"## {repo_name}\n\n{content}\n")

    parts.append("# Requirements\n")
    parts.append(requirement_text)

    parts.append("""
# Task

Based on the requirements above, generate a list of Jira tasks in JSON format.

Return a JSON array where each element has the following fields:
- title: string (task name only, no prefix)
- type: "Story" | "Task" | "Bug"
- priority: "Highest" | "High" | "Medium" | "Low"
- summary: string (2-3 sentence description)
- acceptance_criteria: list of strings
- depends_on: list of task ids (use the "id" field from other tasks)
- id: string (unique identifier, e.g. a UUID or short slug)

Return only valid JSON — no prose before or after. Example:
[
  {
    "id": "task-1",
    "title": "Implement login endpoint",
    "type": "Story",
    "priority": "High",
    "summary": "Create a POST /auth/login endpoint.",
    "acceptance_criteria": ["Returns JWT on valid credentials", "Returns 401 on invalid credentials"],
    "depends_on": []
  }
]
""")

    if team_name:
        parts.append(f"\nTeam name for task prefix: {team_name}")

    return "\n".join(parts)
