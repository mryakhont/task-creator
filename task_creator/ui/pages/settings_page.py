from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QFormLayout,
    QLineEdit, QPushButton, QGroupBox, QLabel, QScrollArea, QMessageBox,
)
from PySide6.QtCore import Qt, Signal

from task_creator.ui.widgets.connection_status import ConnectionStatusWidget


class SettingsPage(QWidget):
    go_back = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._build_ui()

    def _build_ui(self):
        scroll = QScrollArea(self)
        scroll.setWidgetResizable(True)
        container = QWidget()
        scroll.setWidget(container)

        outer = QVBoxLayout(self)
        outer.addWidget(scroll)

        layout = QVBoxLayout(container)
        layout.setSpacing(16)

        # --- Atlassian / Jira ---
        jira_group = QGroupBox("Atlassian / Jira")
        jira_form = QFormLayout(jira_group)
        self._jira_url = QLineEdit()
        self._jira_url.setPlaceholderText("https://myorg.atlassian.net")
        self._atlassian_email = QLineEdit()
        self._atlassian_email.setPlaceholderText("dev@example.com")
        self._atlassian_token = QLineEdit()
        self._atlassian_token.setEchoMode(QLineEdit.EchoMode.Password)
        self._atlassian_token.setPlaceholderText("API token")
        self._project_key = QLineEdit()
        self._project_key.setPlaceholderText("PROJ")
        jira_form.addRow("Jira Base URL:", self._jira_url)
        jira_form.addRow("Email:", self._atlassian_email)
        jira_form.addRow("API Token:", self._atlassian_token)
        jira_form.addRow("Default Project Key:", self._project_key)

        self._jira_status = ConnectionStatusWidget()
        self._jira_test_btn = QPushButton("Test Connection")
        self._jira_test_btn.clicked.connect(self._test_jira)
        jira_status_row = QHBoxLayout()
        jira_status_row.addWidget(self._jira_status)
        jira_status_row.addStretch()
        jira_status_row.addWidget(self._jira_test_btn)
        jira_form.addRow(jira_status_row)

        layout.addWidget(jira_group)

        # --- Bitbucket ---
        bb_group = QGroupBox("Bitbucket")
        bb_form = QFormLayout(bb_group)
        self._bb_workspace = QLineEdit()
        self._bb_workspace.setPlaceholderText("my-org")
        self._bb_token = QLineEdit()
        self._bb_token.setEchoMode(QLineEdit.EchoMode.Password)
        self._bb_token.setPlaceholderText("HTTP Access Token")
        bb_form.addRow("Workspace:", self._bb_workspace)
        bb_form.addRow("API Token:", self._bb_token)

        self._bb_status = ConnectionStatusWidget()
        self._bb_test_btn = QPushButton("Test Connection")
        self._bb_test_btn.clicked.connect(self._test_bitbucket)
        bb_status_row = QHBoxLayout()
        bb_status_row.addWidget(self._bb_status)
        bb_status_row.addStretch()
        bb_status_row.addWidget(self._bb_test_btn)
        bb_form.addRow(bb_status_row)

        layout.addWidget(bb_group)

        # --- Task Naming ---
        naming_group = QGroupBox("Task Naming")
        naming_form = QFormLayout(naming_group)
        self._team_name = QLineEdit()
        self._team_name.setPlaceholderText("BACKEND")
        naming_form.addRow("Team Name:", self._team_name)
        layout.addWidget(naming_group)

        # --- Google OAuth ---
        google_group = QGroupBox("Google OAuth (for Google Docs input)")
        google_form = QFormLayout(google_group)
        self._google_client_id = QLineEdit()
        self._google_client_id.setPlaceholderText("OAuth 2.0 Client ID")
        self._google_client_secret = QLineEdit()
        self._google_client_secret.setEchoMode(QLineEdit.EchoMode.Password)
        self._google_client_secret.setPlaceholderText("Client Secret")
        google_form.addRow("Client ID:", self._google_client_id)
        google_form.addRow("Client Secret:", self._google_client_secret)

        self._google_status = QLabel("Not connected")
        self._google_status.setStyleSheet("color: #757575;")
        self._google_disconnect_btn = QPushButton("Disconnect")
        self._google_disconnect_btn.clicked.connect(self._disconnect_google)
        google_status_row = QHBoxLayout()
        google_status_row.addWidget(self._google_status)
        google_status_row.addStretch()
        google_status_row.addWidget(self._google_disconnect_btn)
        google_form.addRow(google_status_row)
        layout.addWidget(google_group)

        # --- Save / Back ---
        btn_row = QHBoxLayout()
        back_btn = QPushButton("← Back")
        back_btn.clicked.connect(self.go_back)
        self._save_btn = QPushButton("Save Settings")
        self._save_btn.setEnabled(False)
        self._save_btn.clicked.connect(self._save)
        btn_row.addWidget(back_btn)
        btn_row.addStretch()
        btn_row.addWidget(self._save_btn)
        layout.addLayout(btn_row)
        layout.addStretch()

        self._jira_url.textChanged.connect(self._update_save_btn)
        self._atlassian_email.textChanged.connect(self._update_save_btn)

    def showEvent(self, event):
        super().showEvent(event)
        self._load()

    def _update_save_btn(self):
        self._save_btn.setEnabled(
            bool(self._jira_url.text().strip()) and bool(self._atlassian_email.text().strip())
        )

    def _load(self):
        from task_creator.config.settings import load_settings
        from task_creator.config.secret_store import get_secret

        s = load_settings()
        self._jira_url.setText(s.jira_base_url)
        self._atlassian_email.setText(s.atlassian_email)
        self._project_key.setText(s.default_project_key)
        self._bb_workspace.setText(s.bitbucket_workspace)
        self._team_name.setText(s.team_name)

        if get_secret("atlassian_token"):
            self._atlassian_token.setPlaceholderText("••••••••")
        if get_secret("bitbucket_token"):
            self._bb_token.setPlaceholderText("••••••••")

        self._google_client_id.setText(s.google_client_id)
        self._google_client_secret.setText(s.google_client_secret)
        from task_creator.services.google_docs_client import is_connected
        if is_connected():
            self._google_status.setText("Connected ✓")
            self._google_status.setStyleSheet("color: #2e7d32; font-weight: bold;")
        else:
            self._google_status.setText("Not connected")
            self._google_status.setStyleSheet("color: #757575;")

        self._jira_status.reset()
        self._bb_status.reset()

    def _save(self):
        from task_creator.config.settings import load_settings, save_settings
        from task_creator.config.secret_store import set_secret

        s = load_settings()
        s.jira_base_url = self._jira_url.text().strip()
        s.atlassian_email = self._atlassian_email.text().strip()
        s.default_project_key = self._project_key.text().strip()
        s.bitbucket_workspace = self._bb_workspace.text().strip()
        s.team_name = self._team_name.text().strip()
        s.google_client_id = self._google_client_id.text().strip()
        s.google_client_secret = self._google_client_secret.text().strip()
        save_settings(s)

        if self._atlassian_token.text():
            set_secret("atlassian_token", self._atlassian_token.text())
        if self._bb_token.text():
            set_secret("bitbucket_token", self._bb_token.text())

        QMessageBox.information(self, "Saved", "Settings saved successfully.")

    def _test_jira(self):
        from task_creator.services.jira_client import test_connection
        from task_creator.config.secret_store import get_secret

        url = self._jira_url.text().strip()
        email = self._atlassian_email.text().strip()
        token = self._atlassian_token.text() or get_secret("atlassian_token") or ""
        ok, err = test_connection(url, email, token)
        self._jira_status.update_status(ok, err or "")

    def _disconnect_google(self):
        from task_creator.services.google_docs_client import disconnect
        disconnect()
        self._google_status.setText("Not connected")
        self._google_status.setStyleSheet("color: #757575;")

    def _test_bitbucket(self):
        from task_creator.services.bitbucket_client import test_connection
        from task_creator.config.secret_store import get_secret

        workspace = self._bb_workspace.text().strip()
        token = self._bb_token.text() or get_secret("bitbucket_token") or ""
        ok, err = test_connection(workspace, token)
        self._bb_status.update_status(ok, err or "")
