"""Build the application object and wire the services to the main window."""

from __future__ import annotations

import sys

from PySide6.QtWidgets import QApplication

from doctomd import __version__
from doctomd.core.converter import ConversionService
from doctomd.services.queue import JobQueue
from doctomd.ui.main_window import MainWindow


def run(argv: list[str] | None = None) -> int:
    app = QApplication(argv if argv is not None else sys.argv)
    app.setOrganizationName("Akila-Jayasinghe")  # QSettings uses these names
    app.setApplicationName("DocToMD")
    app.setApplicationVersion(__version__)

    queue = JobQueue(ConversionService())
    window = MainWindow(queue)
    window.show()
    code = app.exec()
    queue.wait(5_000)  # let running conversions finish before Python exits
    return code
