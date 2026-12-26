"""The right side of the main window: the result as raw Markdown and rendered."""

from __future__ import annotations

from PySide6.QtCore import QTimer, Signal
from PySide6.QtGui import QFont, QGuiApplication
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QPlainTextEdit,
    QPushButton,
    QTabWidget,
    QTextBrowser,
    QVBoxLayout,
    QWidget,
)

from doctomd.core.models import Job, JobStatus
from doctomd.core.postprocess import stats

RAW_TAB, RENDERED_TAB = 0, 1
REFRESH_DELAY_MS = 300  # wait for a pause in typing before re-rendering


class PreviewPane(QWidget):
    text_edited = Signal(int, str)  # job id, new Markdown
    save_requested = Signal(int)  # job id

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._job: Job | None = None
        self._loading = False

        self.header = QLabel("Select a converted file to see it here.")
        self.header.setWordWrap(True)

        self.raw = QPlainTextEdit()
        self.raw.setFont(QFont("Consolas", 10))
        self.raw.textChanged.connect(self._on_raw_changed)
        self.rendered = QTextBrowser()
        self.rendered.setOpenExternalLinks(True)
        self.tabs = QTabWidget()
        self.tabs.addTab(self.raw, "Raw")
        self.tabs.addTab(self.rendered, "Rendered")
        self.tabs.currentChanged.connect(lambda _index: self._refresh_rendered())

        self.stats_label = QLabel("")
        self.copy_button = QPushButton("Copy")
        self.copy_button.clicked.connect(self.copy_to_clipboard)
        self.save_button = QPushButton("Save")
        self.save_button.clicked.connect(self._on_save)

        buttons = QHBoxLayout()
        buttons.addWidget(self.stats_label, 1)
        buttons.addWidget(self.copy_button)
        buttons.addWidget(self.save_button)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.header)
        layout.addWidget(self.tabs, 1)
        layout.addLayout(buttons)

        self._refresh_timer = QTimer(self)
        self._refresh_timer.setSingleShot(True)
        self._refresh_timer.setInterval(REFRESH_DELAY_MS)
        self._refresh_timer.timeout.connect(self._refresh_after_edit)

        self.show_job(None)

    # ---- called by the main window -------------------------------------------
    def show_job(self, job: Job | None) -> None:
        """Show a job's result, or an explanation when there is none yet."""
        self._job = job
        result = job.result if job is not None else None
        self._loading = True
        self.raw.setPlainText(result.markdown if result is not None else "")
        self._loading = False
        self.raw.setReadOnly(result is None)

        if job is None:
            self.header.setText("Select a converted file to see it here.")
        elif job.status is JobStatus.FAILED and job.error is not None:
            self.header.setText(f"<b>{job.error.title}</b>. {job.error.message} {job.error.fix}")
        elif result is None:
            self.header.setText(f"<b>{job.name}</b>: {job.status.value}…")
        else:
            warning = f"<br>⚠ {result.warning}" if result.warning else ""
            self.header.setText(f"<b>{job.name}</b>{warning}")

        for button in (self.copy_button, self.save_button):
            button.setEnabled(result is not None)
        self._update_stats()
        self._refresh_rendered()

    def copy_to_clipboard(self) -> None:
        QGuiApplication.clipboard().setText(self.raw.toPlainText())

    # ---- internals -----------------------------------------------------------
    def _on_raw_changed(self) -> None:
        if self._loading or self._job is None or self._job.result is None:
            return
        self.text_edited.emit(self._job.id, self.raw.toPlainText())
        self._refresh_timer.start()

    def _refresh_after_edit(self) -> None:
        self._update_stats()
        self._refresh_rendered()

    def _refresh_rendered(self) -> None:
        if self.tabs.currentIndex() == RENDERED_TAB:
            self.rendered.setMarkdown(self.raw.toPlainText())

    def _update_stats(self) -> None:
        text = self.raw.toPlainText()
        self.stats_label.setText(stats(text).summary() if text else "")

    def _on_save(self) -> None:
        if self._job is not None:
            self.save_requested.emit(self._job.id)
