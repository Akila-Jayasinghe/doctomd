"""Phase 0 spike: a minimal window that proves MarkItDown works inside the packaged app.

Phase 2 replaces this with the real main window.
"""

import sys
from pathlib import Path

from markitdown import MarkItDown
from markitdown import __version__ as markitdown_version
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QApplication,
    QFileDialog,
    QLabel,
    QMainWindow,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

PREVIEW_CHARS = 500


def convert(path: Path) -> str:
    """Convert one file to Markdown with MarkItDown and its plugins."""
    return MarkItDown(enable_plugins=True).convert_local(str(path)).markdown


class SpikeWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("DocToMD - packaging spike")
        self.resize(720, 480)

        self.info = QLabel(f"MarkItDown {markitdown_version}. Pick a file to convert.")
        self.button = QPushButton("Open file...")
        self.button.clicked.connect(self.open_file)
        self.output = QPlainTextEdit()
        self.output.setReadOnly(True)
        self.output.setFont(QFont("Consolas", 10))

        layout = QVBoxLayout()
        layout.addWidget(self.info)
        layout.addWidget(self.button)
        layout.addWidget(self.output)
        central = QWidget()
        central.setLayout(layout)
        self.setCentralWidget(central)

    def open_file(self) -> None:
        name, _ = QFileDialog.getOpenFileName(self, "Choose a file to convert")
        if not name:
            return
        path = Path(name)
        try:
            markdown = convert(path)
        except Exception as exc:  # spike: show any failure instead of crashing
            QMessageBox.critical(self, "Conversion failed", f"{type(exc).__name__}: {exc}")
            return
        self.info.setText(f"{path.name}: {len(markdown):,} characters")
        self.output.setPlainText(markdown[:PREVIEW_CHARS])


def selftest(out_file: Path, files: list[Path]) -> int:
    """Convert files without a window and write a report. Used to test the packaged .exe."""
    lines = [f"MarkItDown {markitdown_version}"]
    failures = 0
    for path in files:
        try:
            text = convert(path)
            lines.append(f"OK   {path.name}: {len(text)} chars | {text[:60]!r}")
        except Exception as exc:
            failures += 1
            lines.append(f"FAIL {path.name}: {type(exc).__name__}: {exc}")
    out_file.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return 1 if failures else 0


def main() -> int:
    # Usage: DocToMD.exe --selftest report.txt file1 file2 ...
    if len(sys.argv) >= 3 and sys.argv[1] == "--selftest":
        return selftest(Path(sys.argv[2]), [Path(p) for p in sys.argv[3:]])

    app = QApplication(sys.argv)
    window = SpikeWindow()
    window.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
