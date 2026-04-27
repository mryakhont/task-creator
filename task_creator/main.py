import sys
import shutil

from PySide6.QtWidgets import QApplication, QMessageBox

from task_creator.ui.main_window import MainWindow


def main():
    app = QApplication(sys.argv)
    if shutil.which("claude") is None:
        QMessageBox.warning(
            None,
            "Claude CLI not found",
            "Install Claude Code CLI and run `claude login` before using this app.",
        )
    window = MainWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
