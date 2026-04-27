from unittest.mock import patch
from task_creator.services.claude_cli import check_claude_installed, build_prompt


def test_check_claude_installed_not_found():
    with patch("shutil.which", return_value=None):
        ok, version = check_claude_installed()
    assert ok is False
    assert version is None


def test_check_claude_installed_found():
    import subprocess
    mock_result = subprocess.CompletedProcess(args=[], returncode=0, stdout="1.0.0\n", stderr="")
    with patch("shutil.which", return_value="/usr/local/bin/claude"), \
         patch("subprocess.run", return_value=mock_result):
        ok, version = check_claude_installed()
    assert ok is True
    assert version == "1.0.0"


def test_build_prompt_no_context():
    prompt = build_prompt("Build a login form.", [], "BACKEND")
    assert "Build a login form." in prompt
    assert "BACKEND" in prompt
    assert "JSON" in prompt


def test_build_prompt_with_context():
    contexts = [("my-repo", "## Guidelines\nUse TypeScript.")]
    prompt = build_prompt("Build a login form.", contexts, "FRONTEND")
    assert "my-repo" in prompt
    assert "TypeScript" in prompt
    assert "Build a login form." in prompt


def test_build_prompt_structure():
    prompt = build_prompt("Requirements text", [("repo-a", "Context A")], "TEAM")
    assert "# Repository Context" in prompt
    assert "# Requirements" in prompt
    assert "# Task" in prompt
    assert "repo-a" in prompt
