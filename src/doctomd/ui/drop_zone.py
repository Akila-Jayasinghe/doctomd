"""The big "Drop files here" area shown while the queue is empty."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QFrame, QLabel, QVBoxLayout, QWidget


class DropZone(QFrame):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("dropZone")
        self.setStyleSheet(
            "#dropZone { border: 2px dashed palette(mid); border-radius: 12px; }"
            "#dropZoneTitle { font-size: 16pt; font-weight: 600; }"
        )
        title = QLabel("Drop files here")
        title.setObjectName("dropZoneTitle")
        hint = QLabel(
            "or click Add files (Ctrl+O)\nPDF, Word, PowerPoint, Excel, HTML, code and more"
        )
        for label in (title, hint):
            label.setAlignment(Qt.AlignmentFlag.AlignCenter)

        layout = QVBoxLayout(self)
        layout.addStretch()
        layout.addWidget(title)
        layout.addWidget(hint)
        layout.addStretch()
