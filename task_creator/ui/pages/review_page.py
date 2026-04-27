from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QScrollArea, QLabel,
    QPushButton, QPlainTextEdit, QMessageBox, QAbstractItemView,
    QListWidget, QListWidgetItem, QFileDialog, QTextEdit,
)
from PySide6.QtCore import Signal, Qt

from task_creator.models.types import Task, SessionConfig
from task_creator.ui.widgets.task_card import TaskCard


class _DragDropList(QListWidget):
    """QListWidget with internal drag-drop that keeps the last (locked QA) item pinned."""

    order_changed = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setDragDropMode(QAbstractItemView.DragDropMode.InternalMove)
        self.setDefaultDropAction(Qt.DropAction.MoveAction)
        self.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.setSpacing(4)

    def dropEvent(self, event):
        super().dropEvent(event)
        self._pin_qa_to_bottom()
        self.order_changed.emit()

    def _pin_qa_to_bottom(self):
        """Ensure the locked QA item stays at position count-1."""
        for i in range(self.count()):
            item = self.item(i)
            widget = self.itemWidget(item)
            if isinstance(widget, TaskCard) and widget.task.locked and i != self.count() - 1:
                taken = self.takeItem(i)
                self.addItem(taken)
                self.setItemWidget(taken, widget)
                break


class ReviewPage(QWidget):
    go_back = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._session: SessionConfig | None = None
        self._requirement_text: str = ""
        self._claude_worker = None
        self._build_ui()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(8)

        # Header
        header_row = QHBoxLayout()
        title = QLabel("Review Tasks")
        title.setStyleSheet("font-size: 16px; font-weight: bold;")
        header_row.addWidget(title)
        header_row.addStretch()
        back_btn = QPushButton("← Back")
        back_btn.clicked.connect(self.go_back)
        header_row.addWidget(back_btn)
        layout.addLayout(header_row)

        # Streaming panel (shown during generation)
        self._stream_panel = QPlainTextEdit()
        self._stream_panel.setReadOnly(True)
        self._stream_panel.setPlaceholderText("Generating tasks…")
        self._stream_panel.setFixedHeight(200)
        self._stream_panel.hide()
        layout.addWidget(self._stream_panel)

        # Drag-drop task list
        self._list = _DragDropList()
        self._list.order_changed.connect(self._on_order_changed)
        layout.addWidget(self._list, 1)

        # Regenerate with feedback
        regen_group = QWidget()
        regen_layout = QVBoxLayout(regen_group)
        regen_layout.setContentsMargins(0, 0, 0, 0)
        regen_lbl = QLabel("Extra instructions for regeneration (optional):")
        self._regen_input = QTextEdit()
        self._regen_input.setFixedHeight(60)
        self._regen_input.setPlaceholderText("e.g. 'Focus on backend tasks only, add a migration story'")
        self._regen_btn = QPushButton("Regenerate with Feedback")
        self._regen_btn.clicked.connect(self._regenerate)
        regen_layout.addWidget(regen_lbl)
        regen_layout.addWidget(self._regen_input)
        regen_layout.addWidget(self._regen_btn)
        layout.addWidget(regen_group)

        # Action buttons
        btn_row = QHBoxLayout()
        self._add_btn = QPushButton("+ Add Task")
        self._add_btn.clicked.connect(self._add_task)
        self._create_selected_btn = QPushButton("Create Selected")
        self._create_selected_btn.clicked.connect(self._create_selected)
        self._create_all_btn = QPushButton("Create All in Jira")
        self._create_all_btn.setStyleSheet("font-weight: bold;")
        self._create_all_btn.clicked.connect(self._create_all)
        self._export_btn = QPushButton("Export JSON")
        self._export_btn.clicked.connect(self._export_json)

        btn_row.addWidget(self._add_btn)
        btn_row.addStretch()
        btn_row.addWidget(self._export_btn)
        btn_row.addWidget(self._create_selected_btn)
        btn_row.addWidget(self._create_all_btn)
        layout.addLayout(btn_row)

    # ------------------------------------------------------------------
    # Public API called by MainWindow
    # ------------------------------------------------------------------

    def start_streaming(self):
        self._stream_panel.clear()
        self._stream_panel.show()
        self._clear_list()

    def append_stream_chunk(self, chunk: str):
        self._stream_panel.insertPlainText(chunk)
        sb = self._stream_panel.verticalScrollBar()
        sb.setValue(sb.maximum())

    def load_tasks(self, tasks: list[Task], session: SessionConfig):
        self._stream_panel.hide()
        self._session = session
        self._clear_list()
        for task in tasks:
            self._append_card(task)

    def set_requirement_text(self, text: str):
        self._requirement_text = text

    def show_parse_error(self, raw_output: str):
        self._stream_panel.hide()
        msg = QMessageBox(self)
        msg.setWindowTitle("Parse Error")
        msg.setText("Could not parse Claude's output as JSON.")
        msg.setDetailedText(raw_output)
        msg.addButton("Close", QMessageBox.ButtonRole.RejectRole)
        msg.exec()

    def get_current_tasks(self) -> list[Task]:
        tasks = []
        for i in range(self._list.count()):
            widget = self._list.itemWidget(self._list.item(i))
            if isinstance(widget, TaskCard):
                tasks.append(widget.task)
        return tasks

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _append_card(self, task: Task):
        team = self._session.team_name if self._session else ""
        epic = self._session.epic_name if self._session else ""
        card = TaskCard(task, team_name=team, epic_name=epic)
        card.delete_requested.connect(self._delete_card)

        item = QListWidgetItem(self._list)
        item.setSizeHint(card.sizeHint())
        if task.locked:
            item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsDragEnabled)
        self._list.addItem(item)
        self._list.setItemWidget(item, card)

    def _clear_list(self):
        self._list.clear()

    def _delete_card(self, task_id: str):
        for i in range(self._list.count()):
            item = self._list.item(i)
            widget = self._list.itemWidget(item)
            if isinstance(widget, TaskCard) and widget.task.id == task_id:
                self._list.takeItem(i)
                break

    def _on_order_changed(self):
        pass  # QA pinning handled inside _DragDropList.dropEvent

    def _add_task(self):
        new_task = Task()
        tasks = self.get_current_tasks()
        if tasks and tasks[-1].locked:
            # Remove QA from bottom, insert new task, re-add QA
            qa_item = self._list.takeItem(self._list.count() - 1)
            qa_widget = self._list.itemWidget(qa_item) if qa_item else None
            self._append_card(new_task)
            # Re-add QA at the end
            if qa_item and qa_widget:
                team = self._session.team_name if self._session else ""
                epic = self._session.epic_name if self._session else ""
                qa_task = qa_widget.task
                qa_card = TaskCard(qa_task, team_name=team, epic_name=epic)
                qa_card.delete_requested.connect(self._delete_card)
                qa_item2 = QListWidgetItem(self._list)
                qa_item2.setSizeHint(qa_card.sizeHint())
                qa_item2.setFlags(qa_item2.flags() & ~Qt.ItemFlag.ItemIsDragEnabled)
                self._list.addItem(qa_item2)
                self._list.setItemWidget(qa_item2, qa_card)
        else:
            self._append_card(new_task)

    # ------------------------------------------------------------------
    # Regenerate with feedback
    # ------------------------------------------------------------------

    def _regenerate(self):
        extra = self._regen_input.toPlainText().strip()
        if not self._requirement_text and not extra:
            QMessageBox.information(self, "Nothing to regenerate", "No requirement text available.")
            return
        self._regen_btn.setEnabled(False)
        # Delegate to main_window via a signal on the worker
        from task_creator.services.claude_cli import build_prompt
        from task_creator.services.claude_md_cache import get_cached
        from task_creator.workers.claude_worker import ClaudeWorker

        repo_contexts = []
        if self._session:
            for key in self._session.repo_context_keys:
                entry = get_cached(key)
                if entry and entry.status == "ok" and entry.content:
                    repo_contexts.append((entry.repo_slug, entry.content))

        team = self._session.team_name if self._session else ""
        requirement = self._requirement_text
        if extra:
            requirement = requirement + f"\n\n# Additional Instructions\n{extra}"

        prompt = build_prompt(requirement, repo_contexts, team)
        self._claude_worker = ClaudeWorker(prompt)
        self._claude_worker.chunk_received.connect(self.append_stream_chunk)
        self._claude_worker.finished.connect(self._on_regen_finished)
        self._claude_worker.error.connect(self._on_regen_error)
        self.start_streaming()
        self._claude_worker.start()

    def _on_regen_finished(self, output: str):
        import json
        from task_creator.models.types import Task

        self._regen_btn.setEnabled(True)
        try:
            raw = json.loads(output)
            if isinstance(raw, dict) and "tasks" in raw:
                raw = raw["tasks"]
            tasks = [Task(**{k: v for k, v in t.items() if k in Task.__dataclass_fields__}) for t in raw]
        except (json.JSONDecodeError, TypeError, KeyError):
            self.show_parse_error(output)
            return

        qa_task = Task(
            title="Testing",
            type="Task",
            priority="Medium",
            locked=True,
            depends_on=[t.id for t in tasks],
        )
        tasks.append(qa_task)
        self.load_tasks(tasks, self._session or SessionConfig())

    def _on_regen_error(self, stderr: str):
        self._regen_btn.setEnabled(True)
        self._stream_panel.hide()
        QMessageBox.warning(self, "Claude CLI Error", f"Claude CLI failed:\n\n{stderr}")

    # ------------------------------------------------------------------
    # Jira creation
    # ------------------------------------------------------------------

    def _create_all(self):
        self._launch_jira_worker(self.get_current_tasks())

    def _create_selected(self):
        selected = []
        for i in range(self._list.count()):
            widget = self._list.itemWidget(self._list.item(i))
            if isinstance(widget, TaskCard) and widget.is_checked():
                selected.append(widget.task)
        if not selected:
            QMessageBox.information(self, "No Selection", "No tasks are selected.")
            return
        self._launch_jira_worker(selected)

    def _launch_jira_worker(self, tasks: list[Task]):
        from task_creator.config.settings import load_settings
        from task_creator.config.secret_store import get_secret
        from task_creator.workers.jira_worker import JiraWorker

        s = load_settings()
        token = get_secret("atlassian_token") or ""
        team = self._session.team_name if self._session else ""
        epic = self._session.epic_name if self._session else ""

        self._jira_worker = JiraWorker(
            tasks=tasks,
            base_url=s.jira_base_url,
            email=s.atlassian_email,
            token=token,
            project_key=s.default_project_key,
            team_name=team,
            epic_name=epic,
        )
        self._jira_worker.task_created.connect(self._on_task_created)
        self._jira_worker.task_failed.connect(self._on_task_failed)
        self._jira_worker.auth_failure.connect(self._on_auth_failure)
        self._jira_worker.finished.connect(self._on_creation_done)
        self._create_all_btn.setEnabled(False)
        self._create_selected_btn.setEnabled(False)
        self._jira_worker.start()

    def _on_task_created(self, task_id: str, jira_key: str, jira_url: str):
        for i in range(self._list.count()):
            widget = self._list.itemWidget(self._list.item(i))
            if isinstance(widget, TaskCard) and widget.task.id == task_id:
                widget.mark_created(jira_key, jira_url)
                break

    def _on_task_failed(self, task_id: str, error: str):
        for i in range(self._list.count()):
            widget = self._list.itemWidget(self._list.item(i))
            if isinstance(widget, TaskCard) and widget.task.id == task_id:
                widget.mark_failed(error)
                break

    def _on_auth_failure(self):
        QMessageBox.warning(
            self,
            "Authentication Failed",
            "Jira returned 401. Please check your credentials in Settings.",
        )
        self._on_creation_done()

    def _on_creation_done(self):
        self._create_all_btn.setEnabled(True)
        self._create_selected_btn.setEnabled(True)

    # ------------------------------------------------------------------
    # Export
    # ------------------------------------------------------------------

    def _export_json(self):
        import dataclasses
        import json

        path, _ = QFileDialog.getSaveFileName(self, "Export Tasks", "tasks.json", "JSON (*.json)")
        if not path:
            return
        data = [dataclasses.asdict(t) for t in self.get_current_tasks()]
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
        QMessageBox.information(self, "Exported", f"Tasks exported to {path}")
