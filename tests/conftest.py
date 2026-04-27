import os
import pytest
from unittest.mock import patch


@pytest.fixture(scope="session")
def qapp():
    from PySide6.QtWidgets import QApplication
    import sys
    app = QApplication.instance() or QApplication(sys.argv)
    yield app


@pytest.fixture
def tmp_settings_dir(tmp_path, monkeypatch):
    monkeypatch.setenv("TASK_CREATOR_CONFIG_DIR", str(tmp_path))
    with patch("platformdirs.user_data_dir", return_value=str(tmp_path)):
        yield tmp_path
