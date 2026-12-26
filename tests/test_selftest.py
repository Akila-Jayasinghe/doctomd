from pathlib import Path

from doctomd.__main__ import selftest


def test_selftest_converts_fixtures(fixture_path: Path, tmp_path: Path) -> None:
    report = tmp_path / "report.txt"
    files = [fixture_path / name for name in ("sample.pdf", "sample.docx", "main.py")]
    assert selftest(report, files) == 0
    text = report.read_text(encoding="utf-8")
    assert text.count("OK   ") == 3


def test_selftest_reports_failure(fixture_path: Path, tmp_path: Path) -> None:
    report = tmp_path / "report.txt"
    assert selftest(report, [fixture_path / "does-not-exist.pdf"]) == 1
    assert "FAIL" in report.read_text(encoding="utf-8")
