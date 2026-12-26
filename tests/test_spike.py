from pathlib import Path

import pytest

from doctomd.__main__ import convert, selftest

FIXTURES = Path(__file__).parent / "fixtures"


@pytest.mark.parametrize(
    ("name", "expected"),
    [
        ("main.py", "```python"),
        ("sample.docx", "Sample document"),
        ("sample.pdf", "Sample"),
    ],
)
def test_convert_fixture(name: str, expected: str) -> None:
    assert expected in convert(FIXTURES / name)


def test_selftest_writes_report(tmp_path: Path) -> None:
    report = tmp_path / "report.txt"
    assert selftest(report, [FIXTURES / "main.py"]) == 0
    assert "OK   main.py" in report.read_text(encoding="utf-8")


def test_selftest_reports_failure(tmp_path: Path) -> None:
    report = tmp_path / "report.txt"
    assert selftest(report, [FIXTURES / "does-not-exist.pdf"]) == 1
    assert "FAIL" in report.read_text(encoding="utf-8")
