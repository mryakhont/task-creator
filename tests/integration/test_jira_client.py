import pytest
import httpx

from task_creator.models.types import Task
import task_creator.services.jira_client as jira_client


def _mock_response(method: str, url: str, status: int, **kwargs) -> httpx.Response:
    req = httpx.Request(method, url)
    return httpx.Response(status, request=req, **kwargs)


def test_test_connection_success(monkeypatch):
    def mock_get(url, **kwargs):
        return _mock_response("GET", url, 200, json={"accountId": "abc"})
    monkeypatch.setattr(httpx, "get", mock_get)
    ok, err = jira_client.test_connection("https://myorg.atlassian.net", "user@example.com", "token")
    assert ok is True
    assert err is None


def test_test_connection_failure(monkeypatch):
    def mock_get(url, **kwargs):
        return _mock_response("GET", url, 401, json={"error": "Unauthorized"})
    monkeypatch.setattr(httpx, "get", mock_get)
    ok, err = jira_client.test_connection("https://myorg.atlassian.net", "user@example.com", "bad_token")
    assert ok is False
    assert err is not None


def test_build_adf_description_no_criteria():
    adf = jira_client.build_adf_description("A summary.", [])
    assert adf["type"] == "doc"
    assert adf["version"] == 1
    assert len(adf["content"]) == 1
    assert adf["content"][0]["type"] == "paragraph"


def test_build_adf_description_with_criteria():
    adf = jira_client.build_adf_description("Summary.", ["Criterion 1", "Criterion 2"])
    types = [c["type"] for c in adf["content"]]
    assert "paragraph" in types
    assert "heading" in types
    assert "bulletList" in types


def test_create_issue_returns_key_and_url(monkeypatch):
    def mock_post(url, **kwargs):
        return _mock_response("POST", url, 201, json={
            "id": "10042", "key": "PROJ-42",
            "self": "https://myorg.atlassian.net/rest/api/3/issue/10042",
        })
    monkeypatch.setattr(httpx, "post", mock_post)
    task = Task(title="Test task", type="Story", priority="High",
                summary="A test.", acceptance_criteria=["AC1"])
    key, url = jira_client.create_issue(
        "https://myorg.atlassian.net", "user@x.com", "tok",
        "PROJ", task, "TEAM", "Epic",
    )
    assert key == "PROJ-42"
    assert "PROJ-42" in url


def test_create_issue_raises_on_401(monkeypatch):
    def mock_post(url, **kwargs):
        return _mock_response("POST", url, 401, json={"error": "Unauthorized"})
    monkeypatch.setattr(httpx, "post", mock_post)
    task = Task(title="T")
    with pytest.raises(httpx.HTTPStatusError):
        jira_client.create_issue("https://myorg.atlassian.net", "u", "t", "PROJ", task, "TEAM", "E")


def test_link_issues_silent_on_404(monkeypatch):
    def mock_post(url, **kwargs):
        return _mock_response("POST", url, 404, json={"error": "Not found"})
    monkeypatch.setattr(httpx, "post", mock_post)
    jira_client.link_issues("https://myorg.atlassian.net", "u", "t", "PROJ-1", "PROJ-2")


def test_link_issues_raises_on_500(monkeypatch):
    def mock_post(url, **kwargs):
        return _mock_response("POST", url, 500, json={"error": "Server error"})
    monkeypatch.setattr(httpx, "post", mock_post)
    with pytest.raises(httpx.HTTPStatusError):
        jira_client.link_issues("https://myorg.atlassian.net", "u", "t", "PROJ-1", "PROJ-2")
