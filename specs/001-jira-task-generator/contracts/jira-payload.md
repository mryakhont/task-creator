# Jira REST API Payload Contract

**Phase**: 1 — Design  
**Branch**: `001-jira-task-generator`  
**Date**: 2026-04-26

Defines the exact JSON payloads sent to/from the Jira REST API v3.

---

## Issue Creation

**Endpoint**: `POST {jira_base_url}/rest/api/3/issue`  
**Auth**: `Authorization: Basic base64(email:api_token)`  
**Content-Type**: `application/json`

### Request Body

```json
{
  "fields": {
    "project": {
      "key": "PROJ"
    },
    "summary": "[BACKEND] Auth Revamp - Add OAuth2 endpoint",
    "issuetype": {
      "name": "Story"
    },
    "priority": {
      "name": "High"
    },
    "description": {
      "type": "doc",
      "version": 1,
      "content": [
        {
          "type": "paragraph",
          "content": [
            {
              "type": "text",
              "text": "Adds a new POST /auth/oauth2 endpoint that accepts an authorization code and returns a JWT."
            }
          ]
        },
        {
          "type": "heading",
          "attrs": { "level": 3 },
          "content": [{ "type": "text", "text": "Acceptance Criteria" }]
        },
        {
          "type": "bulletList",
          "content": [
            {
              "type": "listItem",
              "content": [
                {
                  "type": "paragraph",
                  "content": [{ "type": "text", "text": "Endpoint returns JWT on valid OAuth2 code" }]
                }
              ]
            },
            {
              "type": "listItem",
              "content": [
                {
                  "type": "paragraph",
                  "content": [{ "type": "text", "text": "Returns 401 on invalid or expired code" }]
                }
              ]
            }
          ]
        }
      ]
    }
  }
}
```

### Python builder

```python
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
```

### Response (201 Created)

```json
{
  "id": "10042",
  "key": "PROJ-42",
  "self": "https://myorg.atlassian.net/rest/api/3/issue/10042"
}
```

**Derived `jira_url`**: `{jira_base_url}/browse/{key}`

---

## Issue Linking (depends_on)

**Endpoint**: `POST {jira_base_url}/rest/api/3/issueLink`

```json
{
  "type": { "name": "Blocks" },
  "inwardIssue": { "key": "PROJ-43" },
  "outwardIssue": { "key": "PROJ-42" }
}
```

> `PROJ-43` is blocked by `PROJ-42`. The inward issue is the blocker; the outward issue is the blocked one. If the `Blocks` link type is not configured in the Jira instance, log a warning and skip — do not fail the whole creation run.

---

## Field Mappings

| Domain field | Jira field |
|-------------|-----------|
| `task.type` | `fields.issuetype.name` |
| `task.priority` | `fields.priority.name` |
| `task.summary` + `task.acceptance_criteria` | `fields.description` (ADF) |
| `display_title(task, ...)` | `fields.summary` |

---

## Error Handling

| HTTP Status | Meaning | Behaviour |
|------------|---------|-----------|
| 400 | Invalid payload | Log error on task card; continue with remaining tasks |
| 401 | Bad credentials | Stop all creation; prompt user to check Settings |
| 403 | Missing permission | Show error; suggest `Create Issues` project permission |
| 404 | Project key not found | Show error; prompt user to verify project key |
| 429 | Rate limited | Exponential backoff, max 3 retries |
