from pathlib import Path

from pytestqt.qtbot import QtBot

from doctomd.core.converter import ConversionService
from doctomd.core.models import JobStatus
from doctomd.services.queue import JobQueue


def finished(queue: JobQueue) -> bool:
    done, total = queue.counts()
    return done == total


def test_converts_in_background(
    qtbot: QtBot, service: ConversionService, fixture_path: Path
) -> None:
    queue = JobQueue(service)
    jobs = queue.add([str(fixture_path / "main.py"), str(fixture_path / "sample.docx")])
    qtbot.waitUntil(lambda: finished(queue), timeout=30_000)
    assert [job.status for job in jobs] == [JobStatus.DONE, JobStatus.DONE]
    assert jobs[0].result is not None and "```python" in jobs[0].result.markdown


def test_failure_becomes_friendly_error(
    qtbot: QtBot, service: ConversionService, fixture_path: Path
) -> None:
    queue = JobQueue(service)
    (job,) = queue.add([str(fixture_path / "broken.docx")])
    qtbot.waitUntil(lambda: finished(queue), timeout=30_000)
    assert job.status is JobStatus.FAILED
    assert job.error is not None and job.error.title == "Could not read this file"


def test_duplicates_are_skipped(service: ConversionService, fixture_path: Path) -> None:
    queue = JobQueue(service)
    source = str(fixture_path / "main.py")
    assert len(queue.add([source, source], start=False)) == 1
    assert queue.add([source], start=False) == []


def test_cancel_waiting_job(service: ConversionService, fixture_path: Path) -> None:
    queue = JobQueue(service)
    (job,) = queue.add([str(fixture_path / "main.py")], start=False)
    queue.cancel(job.id)
    assert job.status is JobStatus.CANCELLED
    assert queue.counts() == (1, 1)


def test_retry_runs_again(qtbot: QtBot, service: ConversionService, fixture_path: Path) -> None:
    queue = JobQueue(service)
    (job,) = queue.add([str(fixture_path / "main.py")], start=False)
    queue.cancel(job.id)
    queue.retry(job.id)
    qtbot.waitUntil(lambda: job.status is JobStatus.DONE, timeout=30_000)


def test_retry_ignores_done_jobs(
    qtbot: QtBot, service: ConversionService, fixture_path: Path
) -> None:
    queue = JobQueue(service)
    (job,) = queue.add([str(fixture_path / "main.py")])
    qtbot.waitUntil(lambda: job.status is JobStatus.DONE, timeout=30_000)
    queue.retry(job.id)
    assert job.status is JobStatus.DONE


def test_remove_and_clear_finished(
    qtbot: QtBot, service: ConversionService, fixture_path: Path
) -> None:
    queue = JobQueue(service)
    jobs = queue.add([str(fixture_path / "main.py"), str(fixture_path / "sample.csv")])
    queue.add([str(fixture_path / "script.bat")], start=False)
    qtbot.waitUntil(lambda: all(j.status is JobStatus.DONE for j in jobs), timeout=30_000)
    with qtbot.waitSignal(queue.job_removed):
        queue.remove(jobs[0].id)
    queue.clear_finished()
    assert [job.name for job in queue.jobs()] == ["script.bat"]  # still waiting, so kept
    queue.cancel_all_waiting()
    assert queue.jobs()[0].status is JobStatus.CANCELLED


def test_update_markdown_keeps_edits(
    qtbot: QtBot, service: ConversionService, fixture_path: Path
) -> None:
    queue = JobQueue(service)
    (job,) = queue.add([str(fixture_path / "main.py")])
    qtbot.waitUntil(lambda: job.status is JobStatus.DONE, timeout=30_000)
    queue.update_markdown(job.id, "edited")
    assert job.result is not None and job.result.markdown == "edited"


def test_progress_signal(qtbot: QtBot, service: ConversionService, fixture_path: Path) -> None:
    queue = JobQueue(service)
    with qtbot.waitSignal(queue.progress, check_params_cb=lambda done, total: done == total == 1):
        queue.add([str(fixture_path / "main.py")])
    assert queue.wait()


def test_same_file_with_either_slash_is_one_job(
    service: ConversionService, fixture_path: Path
) -> None:
    queue = JobQueue(service)
    path = fixture_path / "main.py"
    jobs = queue.add([str(path), path.as_posix()], start=False)
    assert len(jobs) == 1
    assert jobs[0].source == str(path)
