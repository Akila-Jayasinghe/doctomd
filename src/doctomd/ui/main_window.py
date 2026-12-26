"""The DocToMD main window: toolbar, queue on the left, preview on the right."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QSettings, Qt, QUrl
from PySide6.QtGui import QAction, QCloseEvent, QDesktopServices, QKeySequence
from PySide6.QtWidgets import (
    QFileDialog,
    QLabel,
    QMainWindow,
    QMessageBox,
    QProgressBar,
    QSplitter,
    QWidget,
)

from doctomd.core.errors import to_friendly
from doctomd.core.models import Job, OutputMode
from doctomd.core.output import save
from doctomd.services.queue import JobQueue
from doctomd.ui.preview_pane import PreviewPane
from doctomd.ui.queue_panel import QueuePanel

STATUS_TIMEOUT_MS = 5000


class MainWindow(QMainWindow):
    def __init__(
        self,
        queue: JobQueue,
        settings: QSettings | None = None,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.queue = queue
        self.settings = settings if settings is not None else QSettings()
        self.setWindowTitle("DocToMD")
        self.resize(1100, 700)

        self.queue_panel = QueuePanel()
        self.preview = PreviewPane()
        self.splitter = QSplitter(Qt.Orientation.Horizontal)
        self.splitter.addWidget(self.queue_panel)
        self.splitter.addWidget(self.preview)
        self.splitter.setStretchFactor(0, 2)
        self.splitter.setStretchFactor(1, 3)
        self.setCentralWidget(self.splitter)

        self._build_toolbar()
        self._build_status_bar()
        self._connect()
        self._restore_layout()

    # ---- building ------------------------------------------------------------
    def _build_toolbar(self) -> None:
        toolbar = self.addToolBar("Main")
        toolbar.setObjectName("mainToolbar")
        toolbar.setMovable(False)

        self.add_files_action = QAction("Add files", self)
        self.add_files_action.setShortcut(QKeySequence.StandardKey.Open)  # Ctrl+O
        self.add_files_action.triggered.connect(self.choose_files)

        self.convert_action = QAction("Convert", self)
        self.convert_action.setShortcut(QKeySequence("Ctrl+Return"))
        self.convert_action.triggered.connect(self.queue.start)

        self.clear_action = QAction("Clear finished", self)
        self.clear_action.triggered.connect(self.queue.clear_finished)

        for action in (self.add_files_action, self.convert_action, self.clear_action):
            toolbar.addAction(action)

    def _build_status_bar(self) -> None:
        self.progress_label = QLabel("")
        self.progress_bar = QProgressBar()
        self.progress_bar.setMaximumWidth(220)
        self.progress_bar.setTextVisible(False)
        self.progress_bar.hide()
        self.statusBar().addPermanentWidget(self.progress_label)
        self.statusBar().addPermanentWidget(self.progress_bar)

    def _connect(self) -> None:
        self.queue.job_added.connect(self.queue_panel.add_job)
        self.queue.job_updated.connect(self.queue_panel.update_job)
        self.queue.job_removed.connect(self.queue_panel.remove_job)
        self.queue.progress.connect(self._on_progress)

        self.queue_panel.files_dropped.connect(self.add_sources)
        self.queue_panel.job_selected.connect(self.preview.show_job)
        self.queue_panel.retry_requested.connect(self.queue.retry)
        self.queue_panel.cancel_requested.connect(self.queue.cancel)
        self.queue_panel.remove_requested.connect(self.queue.remove)
        self.queue_panel.open_folder_requested.connect(self.open_folder)

        self.preview.text_edited.connect(self.queue.update_markdown)
        self.preview.save_requested.connect(self.save_job)

    # ---- actions -------------------------------------------------------------
    def add_sources(self, sources: list[str]) -> list[Job]:
        return self.queue.add(sources)

    def choose_files(self) -> None:
        start = str(self.settings.value("lastFolder", str(Path.home())))
        files, _ = QFileDialog.getOpenFileNames(self, "Add files to convert", start)
        if files:
            self.settings.setValue("lastFolder", str(Path(files[0]).parent))
            self.add_sources(files)

    def save_job(self, job_id: int) -> Path | None:
        """Phase 2: save as .md next to the source. Phase 3 adds formats and folders."""
        job = self.queue.get(job_id)
        if job is None or job.result is None:
            return None
        try:
            path = save(job.result, OutputMode.MD)
        except Exception as exc:
            error = to_friendly(exc)
            QMessageBox.warning(self, error.title, f"{error.message}\n\n{error.fix}")
            return None
        self.statusBar().showMessage(f"Saved {path}", STATUS_TIMEOUT_MS)
        return path

    def open_folder(self, job_id: int) -> None:
        job = self.queue.get(job_id)
        if job is not None:
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(Path(job.source).parent)))

    # ---- feedback ------------------------------------------------------------
    def _on_progress(self, finished: int, total: int) -> None:
        busy = finished < total
        self.progress_bar.setVisible(busy)
        self.progress_bar.setRange(0, max(total, 1))
        self.progress_bar.setValue(finished)
        failed = sum(1 for job in self.queue.jobs() if job.error is not None)
        text = f"{finished} of {total} done" if total else ""
        if failed:
            text += f", {failed} failed"
        self.progress_label.setText(text)

    # ---- window state --------------------------------------------------------
    def _restore_layout(self) -> None:
        geometry = self.settings.value("window/geometry")
        if geometry is not None:
            self.restoreGeometry(geometry)
        splitter = self.settings.value("window/splitter")
        if splitter is not None:
            self.splitter.restoreState(splitter)

    def closeEvent(self, event: QCloseEvent) -> None:
        self.settings.setValue("window/geometry", self.saveGeometry())
        self.settings.setValue("window/splitter", self.splitter.saveState())
        self.queue.cancel_all_waiting()
        super().closeEvent(event)
