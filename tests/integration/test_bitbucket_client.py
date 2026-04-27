import httpx

import task_creator.services.bitbucket_client as bitbucket_client


def _mock_response(method: str, url: str, status: int, **kwargs) -> httpx.Response:
    req = httpx.Request(method, url)
    return httpx.Response(status, request=req, **kwargs)


def test_test_connection_success(monkeypatch):
    def mock_get(url, **kwargs):
        return _mock_response("GET", url, 200, json={"username": "user"})
    monkeypatch.setattr(httpx, "get", mock_get)
    ok, err = bitbucket_client.test_connection("myorg", "valid_token")
    assert ok is True
    assert err is None


def test_test_connection_failure(monkeypatch):
    def mock_get(url, **kwargs):
        return _mock_response("GET", url, 401, json={"error": "Unauthorized"})
    monkeypatch.setattr(httpx, "get", mock_get)
    ok, err = bitbucket_client.test_connection("myorg", "bad_token")
    assert ok is False
    assert err is not None


def test_fetch_claude_md_ok(monkeypatch):
    def mock_get(url, **kwargs):
        return _mock_response("GET", url, 200, text="# CLAUDE\nDo things.")
    monkeypatch.setattr(httpx, "get", mock_get)
    entry = bitbucket_client.fetch_claude_md("myorg", "token", "my-repo", "main")
    assert entry.status == "ok"
    assert entry.content == "# CLAUDE\nDo things."
    assert entry.repo_slug == "my-repo"
    assert entry.branch == "main"
    assert entry.fetched_at != ""


def test_fetch_claude_md_not_found(monkeypatch):
    def mock_get(url, **kwargs):
        return _mock_response("GET", url, 404, json={"error": "Not found"})
    monkeypatch.setattr(httpx, "get", mock_get)
    entry = bitbucket_client.fetch_claude_md("myorg", "token", "repo-without-claude-md", "main")
    assert entry.status == "not-found"
    assert entry.content == ""


def test_fetch_claude_md_error(monkeypatch):
    def mock_get(_url, **kwargs):
        raise httpx.ConnectError("Connection refused")
    monkeypatch.setattr(httpx, "get", mock_get)
    entry = bitbucket_client.fetch_claude_md("myorg", "token", "repo", "main")
    assert entry.status == "error"
    assert entry.error_message is not None
    assert entry.content == ""


def test_fetch_claude_md_never_raises(monkeypatch):
    def mock_get(url, **kwargs):
        return _mock_response("GET", url, 500, json={"error": "Server error"})
    monkeypatch.setattr(httpx, "get", mock_get)
    entry = bitbucket_client.fetch_claude_md("myorg", "token", "repo", "main")
    assert entry.status == "error"
