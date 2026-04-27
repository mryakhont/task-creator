from PySide6.QtWidgets import QMainWindow, QStackedWidget, QMenuBar, QWidget, QToolBar
from PySide6.QtGui import QAction
from PySide6.QtCore import Qt


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Task Creator")
        self.resize(900, 700)

        self._stack = QStackedWidget()
        self.setCentralWidget(self._stack)

        self._pages: dict[str, QWidget] = {}
        self._setup_menu()
        self._setup_toolbar()
        self._load_pages()

    def _setup_menu(self):
        menubar = self.menuBar()
        app_menu = menubar.addMenu("App")
        settings_action = QAction("Settings", self)
        settings_action.triggered.connect(lambda: self.navigate_to("settings"))
        app_menu.addAction(settings_action)

    def _setup_toolbar(self):
        toolbar = QToolBar("Main", self)
        toolbar.setMovable(False)
        self.addToolBar(Qt.ToolBarArea.TopToolBarArea, toolbar)

        spacer = QWidget()
        spacer.setSizePolicy(
            spacer.sizePolicy().horizontalPolicy(),
            spacer.sizePolicy().verticalPolicy(),
        )
        from PySide6.QtWidgets import QSizePolicy
        spacer.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        toolbar.addWidget(spacer)

        settings_action = QAction("⚙ Settings", self)
        settings_action.triggered.connect(lambda: self.navigate_to("settings"))
        toolbar.addAction(settings_action)

    def _load_pages(self):
        from task_creator.ui.pages.settings_page import SettingsPage
        from task_creator.ui.pages.input_page import InputPage
        from task_creator.ui.pages.pre_processing_page import PreProcessingPage
        from task_creator.ui.pages.review_page import ReviewPage

        self._settings_page = SettingsPage()
        self._input_page = InputPage()
        self._pre_processing_page = PreProcessingPage()
        self._review_page = ReviewPage()

        for name, page in [
            ("settings", self._settings_page),
            ("input", self._input_page),
            ("pre_processing", self._pre_processing_page),
            ("review", self._review_page),
        ]:
            self._pages[name] = page
            self._stack.addWidget(page)

        self._input_page.requirement_text_ready.connect(self._on_requirement_ready)
        self._pre_processing_page.session_ready.connect(self._on_session_ready)
        self._review_page.go_back.connect(lambda: self.navigate_to("pre_processing"))
        self._settings_page.go_back.connect(lambda: self.navigate_to("input"))

        self.navigate_to("input")

    def navigate_to(self, page_name: str):
        page = self._pages.get(page_name)
        if page:
            self._stack.setCurrentWidget(page)

    def _on_requirement_ready(self, requirement_text: str):
        self._pre_processing_page.set_requirement_text(requirement_text)
        self.navigate_to("pre_processing")

    def _on_session_ready(self, session_config):
        import json
        from task_creator.models.types import Task
        from task_creator.services.claude_cli import build_prompt
        from task_creator.services.claude_md_cache import get_cached
        from task_creator.workers.claude_worker import ClaudeWorker

        repo_contexts = getattr(session_config, "_local_repo_contexts", None)
        if repo_contexts is None:
            repo_contexts = []
            for key in session_config.repo_context_keys:
                entry = get_cached(key)
                if entry and entry.status == "ok" and entry.content:
                    repo_contexts.append((entry.repo_slug, entry.content))

        requirement_text = getattr(self._pre_processing_page, "_requirement_text", "")
        prompt = build_prompt(requirement_text, repo_contexts, session_config.team_name)

        self._current_session = session_config
        self._claude_worker = ClaudeWorker(prompt)
        self._claude_worker.chunk_received.connect(self._review_page.append_stream_chunk)
        self._claude_worker.finished.connect(self._on_claude_finished)
        self._claude_worker.error.connect(self._on_claude_error)
        self._claude_worker.start()

        self._review_page.set_requirement_text(requirement_text)
        self._review_page.start_streaming()
        self.navigate_to("review")

    def _on_claude_finished(self, output: str):
        import json
        from task_creator.models.types import Task

        try:
            raw = json.loads(output)
            if isinstance(raw, dict) and "tasks" in raw:
                raw = raw["tasks"]
            tasks = [Task(**{k: v for k, v in t.items() if k in Task.__dataclass_fields__}) for t in raw]
        except (json.JSONDecodeError, TypeError, KeyError):
            self._review_page.show_parse_error(output)
            return

        qa_task = Task(
            title="Testing",
            type="Task",
            priority="Medium",
            locked=True,
            depends_on=[t.id for t in tasks],
        )
        tasks.append(qa_task)
        self._review_page.load_tasks(tasks, self._current_session)

    def _on_claude_error(self, stderr: str):
        from PySide6.QtWidgets import QMessageBox
        msg = QMessageBox(self)
        msg.setWindowTitle("Claude CLI Error")
        msg.setText(f"Claude CLI failed:\n\n{stderr}")
        retry_btn = msg.addButton("Retry", QMessageBox.ButtonRole.AcceptRole)
        msg.addButton("Cancel", QMessageBox.ButtonRole.RejectRole)
        msg.exec()
        if msg.clickedButton() == retry_btn:
            self._claude_worker.start()
