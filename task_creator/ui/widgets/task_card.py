from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, QTextEdit,
    QPushButton, QComboBox, QListWidget, QListWidgetItem, QCheckBox,
    QMessageBox, QFrame,
)
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QDesktopServices
from PySide6.QtCore import QUrl

from task_creator.models.types import Task


class TaskCard(QWidget):
    delete_requested = Signal(str)

    def __init__(self, task: Task, team_name: str = "", epic_name: str = "", parent=None):
        super().__init__(parent)
        self._task = task
        self._team_name = team_name
        self._epic_name = epic_name
        self._edit_mode = False
        self._build_ui()
        self._set_card_style()

    def _build_ui(self):
        frame = QFrame(self)
        frame.setFrameShape(QFrame.Shape.StyledPanel)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(frame)

        layout = QVBoxLayout(frame)
        layout.setSpacing(6)

        # Header row
        header = QHBoxLayout()
        self._checkbox = QCheckBox()
        self._checkbox.setChecked(True)
        header.addWidget(self._checkbox)

        self._title_label = QLabel(self._display_title())
        self._title_label.setStyleSheet("font-weight: bold; font-size: 13px;")
        self._title_label.setWordWrap(True)
        self._title_edit = QLineEdit(self._task.title)
        self._title_edit.hide()
        header.addWidget(self._title_label, 1)
        header.addWidget(self._title_edit, 1)

        if self._task.locked:
            lock_label = QLabel("🔒")
            header.addWidget(lock_label)

        layout.addLayout(header)

        # Type + Priority
        meta_row = QHBoxLayout()
        self._type_combo = QComboBox()
        self._type_combo.addItems(["Story", "Task", "Bug"])
        self._type_combo.setCurrentText(self._task.type)
        self._priority_combo = QComboBox()
        self._priority_combo.addItems(["Highest", "High", "Medium", "Low"])
        self._priority_combo.setCurrentText(self._task.priority)
        if self._task.locked:
            self._type_combo.setEnabled(False)
            self._priority_combo.setEnabled(False)
        meta_row.addWidget(QLabel("Type:"))
        meta_row.addWidget(self._type_combo)
        meta_row.addWidget(QLabel("Priority:"))
        meta_row.addWidget(self._priority_combo)
        meta_row.addStretch()
        layout.addLayout(meta_row)

        # Summary
        self._summary_label = QLabel(self._task.summary or "(no summary)")
        self._summary_label.setWordWrap(True)
        self._summary_edit = QTextEdit(self._task.summary)
        self._summary_edit.setFixedHeight(60)
        self._summary_edit.hide()
        layout.addWidget(self._summary_label)
        layout.addWidget(self._summary_edit)

        # Acceptance criteria
        ac_label = QLabel("Acceptance Criteria:")
        ac_label.setStyleSheet("font-weight: bold;")
        layout.addWidget(ac_label)

        self._criteria_list = QListWidget()
        self._criteria_list.setFixedHeight(80)
        for c in self._task.acceptance_criteria:
            self._criteria_list.addItem(c)
        layout.addWidget(self._criteria_list)

        ac_btn_row = QHBoxLayout()
        self._add_criterion_btn = QPushButton("+ Add")
        self._add_criterion_btn.clicked.connect(self._add_criterion)
        self._del_criterion_btn = QPushButton("- Remove")
        self._del_criterion_btn.clicked.connect(self._remove_criterion)
        self._add_criterion_btn.hide()
        self._del_criterion_btn.hide()
        ac_btn_row.addWidget(self._add_criterion_btn)
        ac_btn_row.addWidget(self._del_criterion_btn)
        ac_btn_row.addStretch()
        layout.addLayout(ac_btn_row)

        # Jira link (hidden until created)
        self._jira_link = QLabel("")
        self._jira_link.setOpenExternalLinks(False)
        self._jira_link.hide()
        layout.addWidget(self._jira_link)

        self._jira_error_label = QLabel("")
        self._jira_error_label.setStyleSheet("color: red;")
        self._jira_error_label.hide()
        layout.addWidget(self._jira_error_label)

        # Action buttons
        btn_row = QHBoxLayout()
        self._edit_btn = QPushButton("Edit")
        self._edit_btn.clicked.connect(self._toggle_edit)
        self._save_btn = QPushButton("Save")
        self._save_btn.clicked.connect(self._save_edit)
        self._save_btn.hide()
        btn_row.addStretch()
        btn_row.addWidget(self._edit_btn)
        btn_row.addWidget(self._save_btn)

        if not self._task.locked:
            self._delete_btn = QPushButton("Delete")
            self._delete_btn.setStyleSheet("color: red;")
            self._delete_btn.clicked.connect(self._confirm_delete)
            btn_row.addWidget(self._delete_btn)

        layout.addLayout(btn_row)

    def _display_title(self) -> str:
        from task_creator.models.types import display_title
        return display_title(self._task, self._team_name, self._epic_name)

    def _set_card_style(self, color: str = "#f5f5f5"):
        self.setStyleSheet(f"QFrame {{ background: {color}; border-radius: 6px; border: 1px solid #ddd; }}")

    def _toggle_edit(self):
        self._edit_mode = True
        self._title_label.hide()
        self._title_edit.show()
        self._summary_label.hide()
        self._summary_edit.show()
        self._add_criterion_btn.show()
        self._del_criterion_btn.show()
        self._edit_btn.hide()
        self._save_btn.show()

    def _save_edit(self):
        self._task.title = self._title_edit.text().strip()
        self._task.type = self._type_combo.currentText()
        self._task.priority = self._priority_combo.currentText()
        self._task.summary = self._summary_edit.toPlainText().strip()
        self._task.acceptance_criteria = [
            self._criteria_list.item(i).text()
            for i in range(self._criteria_list.count())
        ]

        self._title_label.setText(self._display_title())
        self._title_label.show()
        self._title_edit.hide()
        self._summary_label.setText(self._task.summary or "(no summary)")
        self._summary_label.show()
        self._summary_edit.hide()
        self._add_criterion_btn.hide()
        self._del_criterion_btn.hide()
        self._save_btn.hide()
        self._edit_btn.show()
        self._edit_mode = False

    def _add_criterion(self):
        item = QListWidgetItem("New criterion")
        item.setFlags(item.flags() | Qt.ItemFlag.ItemIsEditable)
        self._criteria_list.addItem(item)
        self._criteria_list.editItem(item)

    def _remove_criterion(self):
        for item in self._criteria_list.selectedItems():
            self._criteria_list.takeItem(self._criteria_list.row(item))

    def _confirm_delete(self):
        reply = QMessageBox.question(
            self,
            "Delete Task",
            f"Delete task \"{self._task.title}\"?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if reply == QMessageBox.StandardButton.Yes:
            self.delete_requested.emit(self._task.id)

    def mark_created(self, jira_key: str, jira_url: str):
        self._task.jira_key = jira_key
        self._task.jira_url = jira_url
        self._jira_link.setText(f'<a href="{jira_url}">{jira_key} ↗</a>')
        self._jira_link.linkActivated.connect(lambda url: QDesktopServices.openUrl(QUrl(url)))
        self._jira_link.show()
        self._set_card_style("#e8f5e9")

    def mark_failed(self, error: str):
        self._jira_error_label.setText(f"Error: {error}")
        self._jira_error_label.show()
        self._set_card_style("#ffebee")

    @property
    def task(self) -> Task:
        return self._task

    def is_checked(self) -> bool:
        return self._checkbox.isChecked()
