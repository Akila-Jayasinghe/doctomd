from datetime import date
from pathlib import Path

import pytest

from doctomd.core.errors import RawModeError
from doctomd.core.models import ConversionResult, OutputMode
from doctomd.core.output import (
    content_for,
    merge,
    save,
    save_merged,
    target_path,
    unique_path,
    url_to_stem,
)


def doc_result(folder: Path, name: str = "report.pdf") -> ConversionResult:
    return ConversionResult(source=str(folder / name), markdown="# Report\n\nText")


def code_result(folder: Path, name: str = "main.py") -> ConversionResult:
    return ConversionResult(
        source=str(folder / name),
        markdown="# main.py\n\n```python\nprint(1)\n```\n",
        is_code=True,
        raw_text="print(1)\n",
    )


@pytest.mark.parametrize(
    ("name", "mode", "expected"),
    [
        ("report.pdf", OutputMode.MD, "report.md"),
        ("report.pdf", OutputMode.TXT, "report.txt"),
        ("main.py", OutputMode.MD, "main.md"),
        ("main.py", OutputMode.RAW, "main.py.txt"),
    ],
)
def test_target_path_names(tmp_path: Path, name: str, mode: OutputMode, expected: str) -> None:
    assert target_path(str(tmp_path / name), mode) == tmp_path / expected


def test_target_path_uses_out_dir(tmp_path: Path) -> None:
    out = tmp_path / "out"
    assert target_path(str(tmp_path / "a.docx"), OutputMode.MD, out) == out / "a.md"


def test_url_target_needs_folder() -> None:
    with pytest.raises(ValueError):
        target_path("https://example.com/page", OutputMode.MD)


def test_url_target_name(tmp_path: Path) -> None:
    path = target_path("https://en.wikipedia.org/wiki/Markdown", OutputMode.MD, tmp_path)
    assert path.name == "en.wikipedia.org-wiki-Markdown.md"


@pytest.mark.parametrize(
    ("url", "stem"),
    [
        ("https://example.com/", "example.com"),
        ("https://www.youtube.com/watch?v=abc", "www.youtube.com-watch"),
        ("https://a.lk/x y/z", "a.lk-x-y-z"),
    ],
)
def test_url_to_stem(url: str, stem: str) -> None:
    assert url_to_stem(url) == stem


def test_url_to_stem_is_limited_in_length() -> None:
    assert len(url_to_stem("https://example.com/" + "a" * 200)) == 80


def test_unique_path_adds_numbers(tmp_path: Path) -> None:
    first = tmp_path / "report.md"
    assert unique_path(first) == first
    first.write_text("x")
    assert unique_path(first) == tmp_path / "report (1).md"
    (tmp_path / "report (1).md").write_text("x")
    assert unique_path(first) == tmp_path / "report (2).md"


def test_save_never_overwrites(tmp_path: Path) -> None:
    result = doc_result(tmp_path)
    first = save(result, OutputMode.MD)
    second = save(result, OutputMode.MD)
    assert first.name == "report.md"
    assert second.name == "report (1).md"
    assert first.read_text(encoding="utf-8") == "# Report\n\nText\n"


def test_save_creates_out_dir_and_uses_lf(tmp_path: Path) -> None:
    out = tmp_path / "new" / "folder"
    path = save(code_result(tmp_path), OutputMode.MD, out)
    assert path.parent == out
    assert b"\r\n" not in path.read_bytes()


def test_raw_mode_writes_original_code(tmp_path: Path) -> None:
    path = save(code_result(tmp_path), OutputMode.RAW)
    assert path.name == "main.py.txt"
    assert path.read_text(encoding="utf-8") == "print(1)\n"


def test_raw_mode_refuses_documents(tmp_path: Path) -> None:
    with pytest.raises(RawModeError):
        content_for(doc_result(tmp_path), OutputMode.RAW)


def test_merge_has_one_section_per_source(tmp_path: Path) -> None:
    text = merge([doc_result(tmp_path), code_result(tmp_path)])
    assert text.startswith("# Merged by DocToMD")
    assert "## File: report.pdf" in text
    assert "## File: main.py" in text
    assert text.index("report.pdf") < text.index("main.py")


def test_save_merged(tmp_path: Path) -> None:
    results = [doc_result(tmp_path), code_result(tmp_path)]
    path = save_merged(results, OutputMode.TXT, tmp_path, today=date(2026, 12, 26))
    assert path.name == "DocToMD-merged-2026-12-26.txt"
    assert "## File: main.py" in path.read_text(encoding="utf-8")


def test_save_merged_refuses_raw_and_empty(tmp_path: Path) -> None:
    with pytest.raises(RawModeError):
        save_merged([code_result(tmp_path)], OutputMode.RAW, tmp_path)
    with pytest.raises(ValueError):
        save_merged([], OutputMode.MD, tmp_path)
