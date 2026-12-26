"""Run conversions on background threads and keep track of every job."""

from __future__ import annotations

from collections.abc import Iterable
from pathlib import Path

from PySide6.QtCore import QObject, QRunnable, QThreadPool, Signal

from doctomd.core.converter import ConversionService
from doctomd.core.errors import FriendlyError, to_friendly
from doctomd.core.models import ConversionResult, Job, JobStatus, is_url

MAX_THREADS = 3
FINISHED = (JobStatus.DONE, JobStatus.FAILED, JobStatus.CANCELLED)


class WorkerSignals(QObject):
    """A QRunnable cannot emit signals itself, so it carries this object."""

    started = Signal(int)  # job id
    finished = Signal(int, object)  # job id, ConversionResult
    failed = Signal(int, object)  # job id, FriendlyError


class ConversionWorker(QRunnable):
    """Converts one source on a pool thread. Never touches widgets."""

    def __init__(self, job_id: int, source: str, service: ConversionService) -> None:
        super().__init__()
        self.job_id = job_id
        self.source = source
        self.service = service
        self.signals = WorkerSignals()

    def run(self) -> None:
        self.signals.started.emit(self.job_id)
        try:
            result = self.service.convert(self.source)
        except Exception as exc:  # every failure becomes a FriendlyError for the UI
            self.signals.failed.emit(self.job_id, to_friendly(exc))
            return
        self.signals.finished.emit(self.job_id, result)


class JobQueue(QObject):
    """Owns the jobs and the thread pool. The UI only talks to this class."""

    job_added = Signal(object)  # Job
    job_updated = Signal(object)  # Job
    job_removed = Signal(int)  # job id
    progress = Signal(int, int)  # finished, total

    def __init__(self, service: ConversionService, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self.service = service
        self.pool = QThreadPool(self)
        self.pool.setMaxThreadCount(MAX_THREADS)
        self._jobs: dict[int, Job] = {}
        self._workers: dict[int, ConversionWorker] = {}  # keeps queued workers alive

    # ---- reading -------------------------------------------------------------
    def jobs(self) -> list[Job]:
        return list(self._jobs.values())

    def get(self, job_id: int) -> Job | None:
        return self._jobs.get(job_id)

    def counts(self) -> tuple[int, int]:
        finished = sum(1 for job in self._jobs.values() if job.status in FINISHED)
        return finished, len(self._jobs)

    # ---- changing ------------------------------------------------------------
    def add(self, sources: Iterable[str], start: bool = True) -> list[Job]:
        """Add new sources (duplicates of ones already listed are skipped)."""
        known = {job.source for job in self._jobs.values()}
        added: list[Job] = []
        for source in sources:
            # one spelling per file, so "C:/a.pdf" and "C:\\a.pdf" count as the same file
            source = source if is_url(source) else str(Path(source))

            if source in known:
                continue
            known.add(source)
            job = Job(source)
            self._jobs[job.id] = job
            added.append(job)
            self.job_added.emit(job)
        self._emit_progress()
        if start:
            self.start()
        return added

    def start(self) -> None:
        """Send every waiting job that is not already queued to the thread pool."""
        for job in self._jobs.values():
            if job.status is JobStatus.WAITING and job.id not in self._workers:
                worker = ConversionWorker(job.id, job.source, self.service)
                worker.signals.started.connect(self._on_started)
                worker.signals.finished.connect(self._on_finished)
                worker.signals.failed.connect(self._on_failed)
                self._workers[job.id] = worker
                self.pool.start(worker)

    def cancel(self, job_id: int) -> None:
        """Waiting jobs are dropped; a running job is marked cancelled and its result ignored."""
        job = self._jobs.get(job_id)
        if job is None or job.status in FINISHED:
            return
        worker = self._workers.get(job_id)
        if worker is not None and self.pool.tryTake(worker):
            del self._workers[job_id]
        job.status = JobStatus.CANCELLED
        self._changed(job)

    def retry(self, job_id: int) -> None:
        job = self._jobs.get(job_id)
        if job is None or job.status not in (JobStatus.FAILED, JobStatus.CANCELLED):
            return
        if job_id in self._workers:  # a cancelled job may still be running
            return
        job.status, job.result, job.error = JobStatus.WAITING, None, None
        self._changed(job)
        self.start()

    def remove(self, job_id: int) -> None:
        job = self._jobs.get(job_id)
        if job is None:
            return
        if job.status not in FINISHED:
            self.cancel(job_id)
        del self._jobs[job_id]
        self.job_removed.emit(job_id)
        self._emit_progress()

    def clear_finished(self) -> None:
        for job in [j for j in self._jobs.values() if j.status in FINISHED]:
            self.remove(job.id)

    def cancel_all_waiting(self) -> None:
        """Used when the window closes: stop jobs that have not started yet."""
        for job in self._jobs.values():
            if job.status is JobStatus.WAITING:
                self.cancel(job.id)

    def update_markdown(self, job_id: int, text: str) -> None:
        """Keep edits made in the preview."""
        job = self._jobs.get(job_id)
        if job is not None and job.result is not None:
            job.result.markdown = text

    def wait(self, msecs: int = 30_000) -> bool:
        """Block until all workers finish (used by tests and on exit)."""
        return self.pool.waitForDone(msecs)

    # ---- worker callbacks (run on the UI thread) -----------------------------
    def _on_started(self, job_id: int) -> None:
        job = self._jobs.get(job_id)
        if job is not None and job.status is JobStatus.WAITING:
            job.status = JobStatus.CONVERTING
            self._changed(job)

    def _on_finished(self, job_id: int, result: ConversionResult) -> None:
        self._workers.pop(job_id, None)
        job = self._jobs.get(job_id)
        if job is None or job.status is JobStatus.CANCELLED:
            return
        job.status, job.result = JobStatus.DONE, result
        self._changed(job)

    def _on_failed(self, job_id: int, error: FriendlyError) -> None:
        self._workers.pop(job_id, None)
        job = self._jobs.get(job_id)
        if job is None or job.status is JobStatus.CANCELLED:
            return
        job.status, job.error = JobStatus.FAILED, error
        self._changed(job)

    def _changed(self, job: Job) -> None:
        self.job_updated.emit(job)
        self._emit_progress()

    def _emit_progress(self) -> None:
        self.progress.emit(*self.counts())
