from pathlib import Path

import pytest
from markitdown import FileConversionException

from doctomd.core.converter import (
    ConversionService,
    is_code_file,
    read_text,
    validate_url,
)
from doctomd.core.errors import InvalidURLError


@pytest.mark.parametrize(
    ("name", "expected"),
    [
        ("sample.pdf", "Sample"),
        ("sample.docx", "Sample document"),
        ("sample.pptx", "Sample slide"),
        ("sample.xlsx", "| Akila | 85 |"),
        ("sample.csv", "| Machine Learning | 3 |"),
        ("sample.html", "# Sample page"),
        ("notebook.ipynb", "# Sample notebook"),
        ("main.py", "```python"),
        ("script.bat", "```batch"),
    ],
)
def test_fixture_converts(
    service: ConversionService, fixture_path: Path, name: str, expected: str
) -> None:
    result = service.convert_file(fixture_path / name)
    assert expected in result.markdown
    assert result.name == name


def test_html_drops_scripts(service: ConversionService, fixture_path: Path) -> None:
    assert "alert" not in service.convert_file(fixture_path / "sample.html").markdown


def test_code_file_keeps_raw_text(service: ConversionService, fixture_path: Path) -> None:
    result = service.convert_file(fixture_path / "main.py")
    assert result.is_code
    assert result.raw_text is not None
    assert result.raw_text.startswith("def greet")


def test_document_has_no_raw_text(service: ConversionService, fixture_path: Path) -> None:
    result = service.convert_file(fixture_path / "sample.docx")
    assert not result.is_code
    assert result.raw_text is None


def test_backticks_in_code_get_a_longer_fence(
    service: ConversionService, fixture_path: Path
) -> None:
    result = service.convert_file(fixture_path / "code_with_backticks.py")
    assert "````python" in result.markdown


def test_empty_file_converts_to_empty_text(service: ConversionService, fixture_path: Path) -> None:
    assert service.convert_file(fixture_path / "empty.txt").markdown.strip() == ""


def test_blank_pdf_gets_scanned_warning(service: ConversionService, fixture_path: Path) -> None:
    result = service.convert_file(fixture_path / "blank.pdf")
    assert result.warning is not None
    assert "scanned" in result.warning


def test_normal_pdf_has_no_warning(service: ConversionService, fixture_path: Path) -> None:
    assert service.convert_file(fixture_path / "sample.pdf").warning is None


def test_broken_file_raises_conversion_error(
    service: ConversionService, fixture_path: Path
) -> None:
    with pytest.raises(FileConversionException):
        service.convert_file(fixture_path / "broken.docx")


def test_missing_file_raises(service: ConversionService, tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        service.convert_file(tmp_path / "nope.pdf")


def test_convert_dispatches_paths(service: ConversionService, fixture_path: Path) -> None:
    assert "```python" in service.convert(str(fixture_path / "main.py")).markdown


@pytest.mark.parametrize(
    ("name", "expected"),
    [
        ("main.py", True),
        ("App.JAVA", True),
        ("Dockerfile", True),
        ("script.ps1", True),
        ("report.pdf", False),
        ("notes.txt", False),
        ("README", False),
    ],
)
def test_is_code_file(name: str, expected: bool) -> None:
    assert is_code_file(Path(name)) is expected


def test_read_text_handles_encodings(tmp_path: Path) -> None:
    utf16 = tmp_path / "utf16.py"
    utf16.write_bytes("x = 'ශ්‍රී'\r\n".encode("utf-16"))  # UTF-16 with BOM, Windows endings
    assert read_text(utf16) == "x = 'ශ්‍රී'\n"

    bom = tmp_path / "bom.py"
    bom.write_bytes(b"\xef\xbb\xbfprint(1)\n")
    assert read_text(bom) == "print(1)\n"

    cp1252 = tmp_path / "old.bat"
    cp1252.write_bytes("echo café\n".encode("cp1252"))
    assert read_text(cp1252) == "echo café\n"


@pytest.mark.parametrize(
    "url",
    ["https://example.com", "http://en.wikipedia.org/wiki/Markdown", "  https://kdu.ac.lk/  "],
)
def test_validate_url_accepts_web_addresses(url: str) -> None:
    assert validate_url(url) == url.strip()


@pytest.mark.parametrize(
    "url",
    ["file:///C:/secret.txt", "ftp://example.com", "example.com", "https://localhost", ""],
)
def test_validate_url_rejects_others(url: str) -> None:
    with pytest.raises(InvalidURLError):
        validate_url(url)


def test_convert_url_rejects_file_urls(service: ConversionService) -> None:
    with pytest.raises(InvalidURLError):
        service.convert("file:///C:/Windows/win.ini")


def test_convert_url_uses_markitdown() -> None:
    from unittest.mock import MagicMock

    from markitdown import DocumentConverterResult

    fake = MagicMock()
    fake.convert_url.return_value = DocumentConverterResult(markdown="# Page", title="Page")
    result = ConversionService(markitdown=fake).convert("https://example.com/page")
    fake.convert_url.assert_called_once_with("https://example.com/page")
    assert result.markdown == "# Page"
    assert result.title == "Page"
    assert not result.is_code
