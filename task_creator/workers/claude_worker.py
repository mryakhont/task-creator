import subprocess

from PySide6.QtCore import QThread, Signal


class ClaudeWorker(QThread):
    chunk_received = Signal(str)
    finished = Signal(str)
    error = Signal(str)

    def __init__(self, prompt: str, parent=None):
        super().__init__(parent)
        self._prompt = prompt

    def run(self):
        try:
            proc = subprocess.Popen(
                ["claude", "--print"],
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
            )
        except FileNotFoundError:
            self.error.emit("claude: command not found — install Claude Code CLI and run `claude login`")
            return

        proc.stdin.write(self._prompt)
        proc.stdin.close()

        output = ""
        for line in proc.stdout:
            output += line
            self.chunk_received.emit(line)

        proc.wait()
        stderr_content = proc.stderr.read()

        if proc.returncode != 0:
            self.error.emit(stderr_content or f"Claude exited with code {proc.returncode}")
        else:
            self.finished.emit(output.strip())
