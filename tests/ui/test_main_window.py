import shutil
from pathlib import Path

import pytest
from PySide6.QtCore import QMimeData, QSettings, QUrl
from PySide6.QtGui import QGuiApplication
from pytestqt.qtbot import QtBot

from doctomd.core.converter import ConversionService
from doctomd.core.models import JobStatus
from doctomd.services.queue import JobQueue
from doctomd.ui.main_window import MainWindow
from doctomd.ui.preview_pane import RENDERED_TAB
from doctomd.ui.queue_panel import human_size, local_files


@pytest.fixture
def window(qtbot: QtBot, service: ConversionService, tmp_path: Path) -> MainWindow:
    settings = QSettings(str(tmp_path / "settings.ini"), QSettings.Format.IniFormat)
    win = MainWindow(JobQueue(service), settings)
    qtbot.addWidget(win)
    win.show()
    return win


def copy_fixture(fixture_path: Path, tmp_path: Path, name: str) -> str:
    """Work on a copy so saving never writes into tests/fixtures."""
    return str(shutil.copy(fixture_path / name, tmp_path / name))


def wait_done(qtbot: QtBot, window: MainWindow) -> None:
    def all_finished() -> None:
        done, total = window.queue.counts()
        assert total and done == total

    qtbot.waitUntil(all_finished, timeout=30_000)


def test_starts_with_drop_zone(window: MainWindow) -> None:
    assert window.windowTitle() == "DocToMD"
    assert window.queue_panel.stack.currentIndex() == 0


def test_add_convert_and_preview(
    qtbot: QtBot, window: MainWindow, fixture_path: Path, tmp_path: Path
) -> None:
    window.add_sources([copy_fixture(fixture_path, tmp_path, "main.py")])
    wait_done(qtbot, window)
    assert window.queue_panel.stack.currentIndex() == 1  # table shown
    assert "```python" in window.preview.raw.toPlainText()
    assert "characters" in window.preview.stats_label.text()
    assert window.progress_label.text() == "1 of 1 done"
    assert window.queue_panel.model.data(window.queue_panel.model.index(0, 3)) == "Done"


def test_rendered_tab(qtbot: QtBot, window: MainWindow, fixture_path: Path, tmp_path: Path) -> None:
    window.add_sources([copy_fixture(fixture_path, tmp_path, "sample.docx")])
    wait_done(qtbot, window)
    window.preview.tabs.setCurrentIndex(RENDERED_TAB)
    assert "Sample document" in window.preview.rendered.toPlainText()


def test_failed_job_shows_friendly_error(
    qtbot: QtBot, window: MainWindow, fixture_path: Path
) -> None:
    window.add_sources([str(fixture_path / "broken.docx")])
    wait_done(qtbot, window)
    model = window.queue_panel.model
    assert model.data(model.index(0, 3)) == "Failed"
    assert "Could not read this file" in window.preview.header.text()
    assert window.progress_label.text() == "1 of 1 done, 1 failed"
    assert not window.preview.save_button.isEnabled()


def test_edit_save_and_copy(
    qtbot: QtBot, window: MainWindow, fixture_path: Path, tmp_path: Path
) -> None:
    source = copy_fixture(fixture_path, tmp_path, "main.py")
    (job,) = window.add_sources([source])
    wait_done(qtbot, window)

    window.preview.raw.setPlainText("# Edited by hand")
    assert job.result is not None and job.result.markdown == "# Edited by hand"

    window.preview.copy_button.click()
    assert QGuiApplication.clipboard().text() == "# Edited by hand"

    path = window.save_job(job.id)
    assert path == tmp_path / "main.md"
    assert path.read_text(encoding="utf-8") == "# Edited by hand\n"


def test_clear_finished_returns_to_drop_zone(
    qtbot: QtBot, window: MainWindow, fixture_path: Path, tmp_path: Path
) -> None:
    window.add_sources([copy_fixture(fixture_path, tmp_path, "sample.csv")])
    wait_done(qtbot, window)
    window.clear_action.trigger()
    assert window.queue_panel.stack.currentIndex() == 0
    assert window.preview.raw.toPlainText() == ""


def test_window_layout_is_saved(window: MainWindow) -> None:
    window.close()
    assert window.settings.value("window/geometry") is not None


def test_local_files_from_drag(fixture_path: Path, tmp_path: Path) -> None:
    mime = QMimeData()
    mime.setUrls(
        [
            QUrl.fromLocalFile(str(fixture_path / "main.py")),
            QUrl.fromLocalFile(str(tmp_path)),  # a folder: ignored until phase 3
            QUrl("https://example.com"),
        ]
    )
    assert local_files(mime) == [str(fixture_path / "main.py")]
    assert local_files(QMimeData()) == []


def test_human_size(tmp_path: Path) -> None:
    small = tmp_path / "a.txt"
    small.write_bytes(b"x" * 10)
    big = tmp_path / "b.bin"
    big.write_bytes(b"x" * 2048)
    assert human_size(str(small)) == "10 B"
    assert human_size(str(big)) == "2.0 KB"
    assert human_size(str(tmp_path / "missing")) == ""
    assert JobStatus.DONE.value == "done"


def test_scanned_pdf_is_flagged(
    qtbot: QtBot, window: MainWindow, fixture_path: Path, tmp_path: Path
) -> None:
    window.add_sources([copy_fixture(fixture_path, tmp_path, "blank.pdf")])
    wait_done(qtbot, window)
    model = window.queue_panel.model
    assert model.data(model.index(0, 3)) == "Done, check"
    assert "scanned" in window.preview.header.text()
