import webbrowser
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs
import threading
import random

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QTabWidget, QLabel,
    QPushButton, QPlainTextEdit, QFileDialog, QMessageBox, QLineEdit,
)
from PySide6.QtCore import Signal


class InputPage(QWidget):
    requirement_text_ready = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._oauth_port: int = 0
        self._build_ui()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(12)

        title = QLabel("Select Requirements Source")
        title.setStyleSheet("font-size: 16px; font-weight: bold;")
        layout.addWidget(title)

        self._tabs = QTabWidget()
        self._tabs.addTab(self._build_local_file_tab(), "Local File")
        self._tabs.addTab(self._build_google_doc_tab(), "Google Doc")
        self._tabs.addTab(self._build_jira_ticket_tab(), "Jira Ticket")
        layout.addWidget(self._tabs)

    # ------------------------------------------------------------------
    # Local File tab
    # ------------------------------------------------------------------

    def _build_local_file_tab(self) -> QWidget:
        tab = QWidget()
        layout = QVBoxLayout(tab)

        browse_row = QHBoxLayout()
        self._file_label = QLabel("No file selected")
        browse_btn = QPushButton("Browse…")
        browse_btn.clicked.connect(self._browse_file)
        browse_row.addWidget(self._file_label, 1)
        browse_row.addWidget(browse_btn)
        layout.addLayout(browse_row)

        self._file_preview = QPlainTextEdit()
        self._file_preview.setReadOnly(True)
        self._file_preview.setPlaceholderText("File contents will appear here…")
        layout.addWidget(self._file_preview, 1)

        self._file_continue_btn = QPushButton("Continue →")
        self._file_continue_btn.setEnabled(False)
        self._file_continue_btn.clicked.connect(self._file_continue)
        layout.addWidget(self._file_continue_btn)

        return tab

    def _browse_file(self):
        path, _ = QFileDialog.getOpenFileName(
            self,
            "Select Requirements File",
            "",
            "Documents (*.md *.txt *.docx *.pdf)",
        )
        if not path:
            return
        from task_creator.services.file_parser import parse_file
        try:
            text = parse_file(path)
            self._file_label.setText(path)
            self._file_preview.setPlainText(text)
            self._file_continue_btn.setEnabled(True)
        except (ValueError, IOError) as e:
            QMessageBox.warning(self, "File Error", str(e))

    def _file_continue(self):
        text = self._file_preview.toPlainText()
        if text:
            self.requirement_text_ready.emit(text)

    # ------------------------------------------------------------------
    # Google Doc tab (T052-T056)
    # ------------------------------------------------------------------

    def _build_google_doc_tab(self) -> QWidget:
        tab = QWidget()
        layout = QVBoxLayout(tab)

        # Auth row
        auth_row = QHBoxLayout()
        self._google_connect_btn = QPushButton("Connect Google Account")
        self._google_connect_btn.clicked.connect(self._connect_google)
        self._google_disconnect_btn = QPushButton("Disconnect")
        self._google_disconnect_btn.clicked.connect(self._disconnect_google)
        self._google_auth_status = QLabel("Not connected")
        self._google_auth_status.setStyleSheet("color: #757575;")
        auth_row.addWidget(self._google_auth_status)
        auth_row.addStretch()
        auth_row.addWidget(self._google_connect_btn)
        auth_row.addWidget(self._google_disconnect_btn)
        layout.addLayout(auth_row)

        # Doc ID + section
        doc_row = QHBoxLayout()
        self._gdoc_id = QLineEdit()
        self._gdoc_id.setPlaceholderText("Google Doc ID (from URL)")
        self._gdoc_id.setEnabled(False)
        doc_row.addWidget(QLabel("Doc ID:"))
        doc_row.addWidget(self._gdoc_id, 1)
        layout.addLayout(doc_row)

        section_row = QHBoxLayout()
        self._gdoc_section = QLineEdit()
        self._gdoc_section.setPlaceholderText("Section heading (optional — leave blank for full doc)")
        self._gdoc_section.setEnabled(False)
        section_row.addWidget(QLabel("Section:"))
        section_row.addWidget(self._gdoc_section, 1)
        layout.addLayout(section_row)

        fetch_row = QHBoxLayout()
        self._gdoc_fetch_btn = QPushButton("Fetch Doc")
        self._gdoc_fetch_btn.setEnabled(False)
        self._gdoc_fetch_btn.clicked.connect(self._fetch_google_doc)
        fetch_row.addStretch()
        fetch_row.addWidget(self._gdoc_fetch_btn)
        layout.addLayout(fetch_row)

        self._gdoc_preview = QPlainTextEdit()
        self._gdoc_preview.setReadOnly(True)
        self._gdoc_preview.setPlaceholderText("Doc contents will appear here…")
        layout.addWidget(self._gdoc_preview, 1)

        self._gdoc_continue_btn = QPushButton("Continue →")
        self._gdoc_continue_btn.setEnabled(False)
        self._gdoc_continue_btn.clicked.connect(self._gdoc_continue)
        layout.addWidget(self._gdoc_continue_btn)

        self._refresh_google_ui()
        return tab

    def _refresh_google_ui(self):
        from task_creator.services.google_docs_client import is_connected
        connected = is_connected()
        if connected:
            self._google_auth_status.setText("Connected ✓")
            self._google_auth_status.setStyleSheet("color: #2e7d32; font-weight: bold;")
        else:
            self._google_auth_status.setText("Not connected")
            self._google_auth_status.setStyleSheet("color: #757575;")
        self._gdoc_id.setEnabled(connected)
        self._gdoc_section.setEnabled(connected)
        self._gdoc_fetch_btn.setEnabled(connected)
        self._google_connect_btn.setEnabled(not connected)
        self._google_disconnect_btn.setEnabled(connected)

    def _connect_google(self):
        from task_creator.config.settings import load_settings
        from task_creator.services.google_docs_client import get_auth_url, exchange_code

        s = load_settings()
        if not s.google_client_id or not s.google_client_secret:
            QMessageBox.warning(
                self,
                "Google OAuth not configured",
                "Enter your Google OAuth Client ID and Client Secret in Settings first.",
            )
            return

        self._oauth_port = random.randint(49152, 65535)
        auth_url = get_auth_url(s.google_client_id, s.google_client_secret, self._oauth_port)
        webbrowser.open(auth_url)

        # Start loopback server to capture the auth code
        port = self._oauth_port
        client_id = s.google_client_id
        client_secret = s.google_client_secret
        callback_done = threading.Event()
        captured_code: list[str] = []

        class _Handler(BaseHTTPRequestHandler):
            def do_GET(self):
                qs = parse_qs(urlparse(self.path).query)
                code = qs.get("code", [""])[0]
                if code:
                    captured_code.append(code)
                self.send_response(200)
                self.end_headers()
                self.wfile.write(b"<html><body><h2>Authentication successful. You may close this tab.</h2></body></html>")
                callback_done.set()

            def log_message(self, format, *args):
                pass  # suppress console output

        server = HTTPServer(("127.0.0.1", port), _Handler)
        server.timeout = 1

        def _serve():
            while not callback_done.is_set():
                server.handle_request()
            server.server_close()

        threading.Thread(target=_serve, daemon=True).start()

        def _poll():
            if callback_done.is_set():
                timer.stop()
                if captured_code:
                    try:
                        exchange_code(client_id, client_secret, port, captured_code[0])
                        self._refresh_google_ui()
                    except Exception as e:
                        QMessageBox.warning(self, "OAuth Error", str(e))
            else:
                pass  # keep polling

        from PySide6.QtCore import QTimer
        timer = QTimer(self)
        timer.timeout.connect(_poll)
        timer.start(500)

    def _disconnect_google(self):
        from task_creator.services.google_docs_client import disconnect
        disconnect()
        self._gdoc_preview.clear()
        self._gdoc_continue_btn.setEnabled(False)
        self._refresh_google_ui()

    def _fetch_google_doc(self):
        from task_creator.config.secret_store import get_secret
        from task_creator.services.google_docs_client import fetch_doc
        import google.auth.exceptions

        refresh_token = get_secret("google_refresh_token") or ""
        doc_id = self._gdoc_id.text().strip()
        section = self._gdoc_section.text().strip() or None

        if not doc_id:
            QMessageBox.warning(self, "Missing Doc ID", "Enter a Google Doc ID.")
            return
        if not refresh_token:
            QMessageBox.warning(self, "Not Connected", "Connect your Google account first.")
            return

        try:
            text = fetch_doc(doc_id, refresh_token, section)
            self._gdoc_preview.setPlainText(text)
            self._gdoc_continue_btn.setEnabled(True)
        except Exception as e:
            if "RefreshError" in type(e).__name__ or "RefreshError" in str(type(e)):
                reply = QMessageBox.question(
                    self,
                    "Token Expired",
                    "Google token expired. Re-authenticate?",
                    QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                )
                if reply == QMessageBox.StandardButton.Yes:
                    self._disconnect_google()
                    self._connect_google()
            else:
                QMessageBox.warning(self, "Fetch Error", str(e))

    def _gdoc_continue(self):
        text = self._gdoc_preview.toPlainText()
        if text:
            self.requirement_text_ready.emit(text)

    # ------------------------------------------------------------------
    # Jira Ticket tab (T057-T060)
    # ------------------------------------------------------------------

    def _build_jira_ticket_tab(self) -> QWidget:
        tab = QWidget()
        layout = QVBoxLayout(tab)

        key_row = QHBoxLayout()
        self._jira_key_input = QLineEdit()
        self._jira_key_input.setPlaceholderText("PROJ-123")
        fetch_btn = QPushButton("Fetch")
        fetch_btn.clicked.connect(self._fetch_jira_ticket)
        key_row.addWidget(QLabel("Issue Key:"))
        key_row.addWidget(self._jira_key_input, 1)
        key_row.addWidget(fetch_btn)
        layout.addLayout(key_row)

        self._jira_error_label = QLabel("")
        self._jira_error_label.setStyleSheet("color: red;")
        layout.addWidget(self._jira_error_label)

        self._jira_preview = QPlainTextEdit()
        self._jira_preview.setReadOnly(True)
        self._jira_preview.setPlaceholderText("Jira issue description will appear here…")
        layout.addWidget(self._jira_preview, 1)

        self._jira_continue_btn = QPushButton("Continue →")
        self._jira_continue_btn.setEnabled(False)
        self._jira_continue_btn.clicked.connect(self._jira_continue)
        layout.addWidget(self._jira_continue_btn)

        return tab

    def _fetch_jira_ticket(self):
        from task_creator.services.jira_client import fetch_issue
        from task_creator.config.settings import load_settings
        from task_creator.config.secret_store import get_secret
        import httpx

        self._jira_error_label.setText("")
        key = self._jira_key_input.text().strip()
        if not key:
            return

        s = load_settings()
        token = get_secret("atlassian_token") or ""
        try:
            text = fetch_issue(s.jira_base_url, s.atlassian_email, token, key)
            self._jira_preview.setPlainText(text)
            self._jira_continue_btn.setEnabled(True)
        except httpx.HTTPStatusError as e:
            if e.response.status_code == 404:
                self._jira_error_label.setText(f"Issue {key!r} not found.")
            elif e.response.status_code == 401:
                self._jira_error_label.setText("Authentication failed — check Settings.")
            else:
                self._jira_error_label.setText(f"HTTP error: {e.response.status_code}")
        except Exception as e:
            self._jira_error_label.setText(str(e))

    def _jira_continue(self):
        text = self._jira_preview.toPlainText()
        if text:
            self.requirement_text_ready.emit(text)
