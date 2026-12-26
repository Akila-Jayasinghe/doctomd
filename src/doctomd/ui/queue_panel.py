"""The list of jobs on the left of the main window, plus drag and drop."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import (
    QAbstractTableModel,
    QMimeData,
    QModelIndex,
    QPersistentModelIndex,
    QPoint,
    Qt,
    Signal,
)
from PySide6.QtGui import QAction, QBrush, QColor, QDragEnterEvent, QDropEvent
from PySide6.QtWidgets import (
    QAbstractItemView,
    QHeaderView,
    QMenu,
    QStackedWidget,
    QTableView,
    QVBoxLayout,
    QWidget,
)

from doctomd.core.models import Job, JobStatus, is_url
from doctomd.ui.drop_zone import DropZone

COLUMNS = ("Name", "Type", "Size", "Status")
STATUS_TEXT = {
    JobStatus.WAITING: "Waiting",
    JobStatus.CONVERTING: "Converting…",
    JobStatus.DONE: "Done",
    JobStatus.FAILED: "Failed",
    JobStatus.CANCELLED: "Cancelled",
}
WARNING_COLOUR = QColor("#ef6c00")
STATUS_COLOUR = {
    JobStatus.DONE: QColor("#2e7d32"),
    JobStatus.FAILED: QColor("#c62828"),
    JobStatus.CANCELLED: QColor("#757575"),
}

Index = QModelIndex | QPersistentModelIndex


def local_files(mime: QMimeData) -> list[str]:
    """Paths of the local files (not folders) in dragged data."""
    if not mime.hasUrls():
        return []
    # str(Path(...)) turns Qt's "C:/x/y.pdf" into Windows' usual "C:\\x\\y.pdf"
    paths = [str(Path(url.toLocalFile())) for url in mime.urls() if url.isLocalFile()]
    return [p for p in paths if Path(p).is_file()]


def human_size(path: str) -> str:
    try:
        size = float(Path(path).stat().st_size)
    except OSError:
        return ""
    for unit in ("B", "KB", "MB"):
        if size < 1024:
            return f"{size:.0f} {unit}" if unit == "B" else f"{size:.1f} {unit}"
        size /= 1024
    return f"{size:.1f} GB"


class JobTableModel(QAbstractTableModel):
    """Rows are jobs, in the order they were added."""

    def __init__(self) -> None:
        super().__init__()
        self._jobs: list[Job] = []

    # ---- Qt model API --------------------------------------------------------
    def rowCount(self, parent: Index = QModelIndex()) -> int:  # noqa: B008
        return 0 if parent.isValid() else len(self._jobs)

    def columnCount(self, parent: Index = QModelIndex()) -> int:  # noqa: B008
        return 0 if parent.isValid() else len(COLUMNS)

    def headerData(
        self, section: int, orientation: Qt.Orientation, role: int = Qt.ItemDataRole.DisplayRole
    ) -> str | None:
        if orientation is Qt.Orientation.Horizontal and role == Qt.ItemDataRole.DisplayRole:
            return COLUMNS[section]
        return None

    def data(self, index: Index, role: int = Qt.ItemDataRole.DisplayRole) -> object:
        if not index.isValid():
            return None
        job = self._jobs[index.row()]
        column = index.column()
        if role == Qt.ItemDataRole.DisplayRole:
            if column == 0:
                return job.name
            if column == 1:
                return "Web page" if is_url(job.source) else Path(job.source).suffix.lstrip(".")
            if column == 2:
                return "" if is_url(job.source) else human_size(job.source)
            if self._has_warning(job):
                return "Done, check"
            return STATUS_TEXT[job.status]
        if role == Qt.ItemDataRole.ForegroundRole and column == 3:
            if self._has_warning(job):
                return QBrush(WARNING_COLOUR)
            colour = STATUS_COLOUR.get(job.status)
            return QBrush(colour) if colour else None
        if role == Qt.ItemDataRole.ToolTipRole:
            if job.error is not None:
                return f"{job.error.title}\n{job.error.message}\n{job.error.fix}"
            if job.result is not None and job.result.warning:
                return job.result.warning
            return job.source
        return None

    @staticmethod
    def _has_warning(job: Job) -> bool:
        return job.status is JobStatus.DONE and bool(job.result and job.result.warning)

    # ---- our API -------------------------------------------------------------
    def add_job(self, job: Job) -> None:
        row = len(self._jobs)
        self.beginInsertRows(QModelIndex(), row, row)
        self._jobs.append(job)
        self.endInsertRows()

    def update_job(self, job: Job) -> None:
        row = self.row_of(job.id)
        if row >= 0:
            self.dataChanged.emit(self.index(row, 0), self.index(row, len(COLUMNS) - 1))

    def remove_job(self, job_id: int) -> None:
        row = self.row_of(job_id)
        if row >= 0:
            self.beginRemoveRows(QModelIndex(), row, row)
            del self._jobs[row]
            self.endRemoveRows()

    def row_of(self, job_id: int) -> int:
        return next((i for i, job in enumerate(self._jobs) if job.id == job_id), -1)

    def job_at(self, row: int) -> Job | None:
        return self._jobs[row] if 0 <= row < len(self._jobs) else None


class QueuePanel(QWidget):
    """Shows the drop zone when empty, otherwise the job table. Accepts dropped files."""

    files_dropped = Signal(list)  # list[str]
    job_selected = Signal(object)  # Job or None
    retry_requested = Signal(int)
    remove_requested = Signal(int)
    cancel_requested = Signal(int)
    open_folder_requested = Signal(int)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setAcceptDrops(True)
        self.model = JobTableModel()

        self.table = QTableView()
        self.table.setModel(self.model)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.verticalHeader().hide()
        header = self.table.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self.table.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.table.customContextMenuRequested.connect(self._show_menu)
        self.table.selectionModel().currentRowChanged.connect(self._on_row_changed)

        self.stack = QStackedWidget()
        self.stack.addWidget(DropZone())  # index 0
        self.stack.addWidget(self.table)  # index 1
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.stack)

        for signal in (self.model.rowsInserted, self.model.rowsRemoved):
            signal.connect(self._update_stack)

    # ---- called by the main window -------------------------------------------
    def add_job(self, job: Job) -> None:
        self.model.add_job(job)
        if self.model.rowCount() == 1:
            self.table.selectRow(0)

    def update_job(self, job: Job) -> None:
        self.model.update_job(job)
        if job is self.selected_job():
            self.job_selected.emit(job)

    def remove_job(self, job_id: int) -> None:
        self.model.remove_job(job_id)
        if self.selected_job() is None:
            self.job_selected.emit(None)

    def selected_job(self) -> Job | None:
        index = self.table.currentIndex()
        return self.model.job_at(index.row()) if index.isValid() else None

    # ---- drag and drop -------------------------------------------------------
    def dragEnterEvent(self, event: QDragEnterEvent) -> None:
        if local_files(event.mimeData()):
            event.acceptProposedAction()
        else:
            event.ignore()

    def dropEvent(self, event: QDropEvent) -> None:
        paths = local_files(event.mimeData())
        if paths:
            event.acceptProposedAction()
            self.files_dropped.emit(paths)

    # ---- internals -----------------------------------------------------------
    def _update_stack(self) -> None:
        self.stack.setCurrentIndex(1 if self.model.rowCount() else 0)

    def _on_row_changed(self, current: QModelIndex, _previous: QModelIndex) -> None:
        self.job_selected.emit(self.model.job_at(current.row()))

    def _show_menu(self, pos: QPoint) -> None:
        job = self.model.job_at(self.table.indexAt(pos).row())
        if job is None:
            return
        menu = QMenu(self)
        if job.status in (JobStatus.FAILED, JobStatus.CANCELLED):
            self._add_action(menu, "Retry", lambda: self.retry_requested.emit(job.id))
        if job.status in (JobStatus.WAITING, JobStatus.CONVERTING):
            self._add_action(menu, "Cancel", lambda: self.cancel_requested.emit(job.id))
        if not is_url(job.source):
            self._add_action(
                menu, "Open containing folder", lambda: self.open_folder_requested.emit(job.id)
            )
        self._add_action(menu, "Remove", lambda: self.remove_requested.emit(job.id))
        menu.exec(self.table.viewport().mapToGlobal(pos))

    @staticmethod
    def _add_action(menu: QMenu, text: str, slot: object) -> QAction:
        action = menu.addAction(text)
        action.triggered.connect(slot)
        return action
