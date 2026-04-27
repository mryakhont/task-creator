import webbrowser
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs
import threading
import random

from task_creator.config.secret_store import get_secret, set_secret, delete_secret


def get_auth_url(client_id: str, client_secret: str, redirect_port: int) -> str:
    from google_auth_oauthlib.flow import InstalledAppFlow
    client_config = {
        "installed": {
            "client_id": client_id,
            "client_secret": client_secret,
            "redirect_uris": [f"http://127.0.0.1:{redirect_port}"],
            "auth_uri": "https://accounts.google.com/o/oauth2/auth",
            "token_uri": "https://oauth2.googleapis.com/token",
        }
    }
    flow = InstalledAppFlow.from_client_config(
        client_config,
        scopes=["https://www.googleapis.com/auth/documents.readonly"],
        redirect_uri=f"http://127.0.0.1:{redirect_port}",
    )
    auth_url, _ = flow.authorization_url(prompt="consent", access_type="offline")
    return auth_url


def exchange_code(client_id: str, client_secret: str, redirect_port: int, code: str) -> str:
    from google_auth_oauthlib.flow import InstalledAppFlow
    client_config = {
        "installed": {
            "client_id": client_id,
            "client_secret": client_secret,
            "redirect_uris": [f"http://127.0.0.1:{redirect_port}"],
            "auth_uri": "https://accounts.google.com/o/oauth2/auth",
            "token_uri": "https://oauth2.googleapis.com/token",
        }
    }
    flow = InstalledAppFlow.from_client_config(
        client_config,
        scopes=["https://www.googleapis.com/auth/documents.readonly"],
        redirect_uri=f"http://127.0.0.1:{redirect_port}",
    )
    flow.fetch_token(code=code)
    refresh_token = flow.credentials.refresh_token
    set_secret("google_refresh_token", refresh_token)
    return refresh_token


def fetch_doc(doc_id: str, refresh_token: str, section: str | None = None) -> str:
    import google.auth.transport.requests
    import google.oauth2.credentials
    from googleapiclient.discovery import build

    creds = google.oauth2.credentials.Credentials(
        token=None,
        refresh_token=refresh_token,
        token_uri="https://oauth2.googleapis.com/token",
        scopes=["https://www.googleapis.com/auth/documents.readonly"],
    )
    creds.refresh(google.auth.transport.requests.Request())
    service = build("docs", "v1", credentials=creds)
    doc = service.documents().get(documentId=doc_id).execute()

    full_text = _extract_text(doc)
    if section:
        return _extract_section(full_text, section)
    return full_text


def is_connected() -> bool:
    return get_secret("google_refresh_token") is not None


def disconnect() -> None:
    delete_secret("google_refresh_token")


def _extract_text(doc: dict) -> str:
    parts = []
    for elem in doc.get("body", {}).get("content", []):
        paragraph = elem.get("paragraph")
        if paragraph:
            for pe in paragraph.get("elements", []):
                tr = pe.get("textRun")
                if tr:
                    parts.append(tr.get("content", ""))
    return "".join(parts)


def _extract_section(text: str, heading: str) -> str:
    lines = text.splitlines()
    in_section = False
    result = []
    for line in lines:
        if line.strip().lower() == heading.strip().lower():
            in_section = True
            continue
        if in_section:
            if line.startswith("#") and line.strip().lower() != heading.strip().lower():
                break
            result.append(line)
    return "\n".join(result)
