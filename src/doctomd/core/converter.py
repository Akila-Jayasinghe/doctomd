"""Convert files and URLs to Markdown with MarkItDown and the markitdown-code plugin."""

from __future__ import annotations

import io
from pathlib import Path

from markitdown import MarkItDown, StreamInfo
from markitdown_code import CodeConverter

from doctomd.core.errors import InvalidURLError
from doctomd.core.models import ConversionResult, is_url

# A PDF that gives less text than this is probably a scanned image.
SCANNED_PDF_MIN_CHARS = 20

_code_detector = CodeConverter()


def is_code_file(path: Path) -> bool:
    """True when the markitdown-code plugin treats this file as source code."""
    info = StreamInfo(filename=path.name, extension=path.suffix.lower() or None)
    return bool(_code_detector.accepts(io.BytesIO(), info))


def read_text(path: Path) -> str:
    """Read a text file whatever its encoding (UTF-8, UTF-16 with BOM, Windows-1252)."""
    raw = path.read_bytes()
    if raw.startswith((b"\xff\xfe", b"\xfe\xff")):
        text = raw.decode("utf-16")
    else:
        try:
            text = raw.decode("utf-8-sig")
        except UnicodeDecodeError:
            text = raw.decode("cp1252", errors="replace")
    return text.replace("\r\n", "\n")


def validate_url(url: str) -> str:
    """Return the URL without surrounding spaces, or raise InvalidURLError."""
    url = url.strip()
    if not is_url(url) or "." not in url.split("//", 1)[-1].split("/", 1)[0]:
        raise InvalidURLError(f"Not an http(s) web address: {url!r}")
    return url


class ConversionService:
    """One MarkItDown instance, reused for every conversion."""

    def __init__(self, markitdown: MarkItDown | None = None) -> None:
        self._md = markitdown or MarkItDown(enable_plugins=True)

    def convert(self, source: str) -> ConversionResult:
        """Convert a file path or an http(s) URL. Other schemes (file://, ftp://) are refused."""
        if "://" in source:
            return self.convert_url(source)
        return self.convert_file(Path(source))

    def convert_file(self, path: Path) -> ConversionResult:
        if not path.is_file():
            raise FileNotFoundError(f"No such file: {path}")
        converted = self._md.convert_local(path)
        code = is_code_file(path)
        warning = None
        nearly_empty = len(converted.markdown.strip()) < SCANNED_PDF_MIN_CHARS
        if path.suffix.lower() == ".pdf" and nearly_empty:
            warning = "Almost no text was found. This is probably a scanned PDF (images of pages)."
        return ConversionResult(
            source=str(path),
            markdown=converted.markdown,
            title=converted.title,
            is_code=code,
            raw_text=read_text(path) if code else None,
            warning=warning,
        )

    def convert_url(self, url: str) -> ConversionResult:
        url = validate_url(url)
        converted = self._md.convert_url(url)
        return ConversionResult(source=url, markdown=converted.markdown, title=converted.title)
