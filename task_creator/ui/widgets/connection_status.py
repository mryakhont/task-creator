from PySide6.QtWidgets import QLabel
from PySide6.QtCore import Qt


class ConnectionStatusWidget(QLabel):
    def __init__(self, parent=None):
        super().__init__("Not tested", parent)
        self._apply_style("grey")

    def update_status(self, success: bool, message: str = ""):
        if success:
            self.setText("Connected ✓")
            self._apply_style("green")
        else:
            self.setText(f"Error: {message}" if message else "Error")
            self._apply_style("red")

    def reset(self):
        self.setText("Not tested")
        self._apply_style("grey")

    def _apply_style(self, color: str):
        colors = {
            "green": "#2e7d32",
            "red": "#c62828",
            "grey": "#757575",
        }
        self.setStyleSheet(f"color: {colors.get(color, '#757575')}; font-weight: bold;")
