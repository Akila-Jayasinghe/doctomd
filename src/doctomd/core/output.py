"""Decide output file names and write results to disk."""

from __future__ import annotations

import re
from collections.abc import Sequence
from datetime import date
from pathlib import Path
from urllib.parse import urlparse

from doctomd.core.errors import RawModeError
from doctomd.core.models import ConversionResult, OutputMode, is_url

EXTENSIONS = {OutputMode.MD: ".md", OutputMode.TXT: ".txt", OutputMode.RAW: ".txt"}
MAX_STEM = 80


def url_to_stem(url: str) -> str:
    """'https://en.wikipedia.org/wiki/Markdown' -> 'en.wikipedia.org-wiki-Markdown'."""
    parsed = urlparse(url)
    text = f"{parsed.netloc}{parsed.path}".rstrip("/")
    stem = re.sub(r"[^A-Za-z0-9._-]+", "-", text).strip("-.")
    return stem[:MAX_STEM] or "web-page"


def unique_path(path: Path) -> Path:
    """Return path, or 'name (1).ext', 'name (2).ext' ... if it already exists."""
    if not path.exists():
        return path
    counter = 1
    while True:
        candidate = path.with_name(f"{path.stem} ({counter}){path.suffix}")
        if not candidate.exists():
            return candidate
        counter += 1


def target_path(source: str, mode: OutputMode, out_dir: Path | None = None) -> Path:
    """Where a result should be saved. Never returns an existing file."""
    if is_url(source):
        if out_dir is None:
            raise ValueError("Web pages need an output folder.")
        folder, stem = out_dir, url_to_stem(source)
    else:
        src = Path(source)
        folder = out_dir if out_dir is not None else src.parent
        # raw keeps the code extension visible: main.py -> main.py.txt
        stem = src.name if mode is OutputMode.RAW else src.stem
    return unique_path(folder / f"{stem}{EXTENSIONS[mode]}")


def content_for(result: ConversionResult, mode: OutputMode) -> str:
    """The text to write for this result in this mode."""
    if mode is OutputMode.RAW:
        if not result.is_code or result.raw_text is None:
            raise RawModeError(f"{result.name} is not a code file")
        return result.raw_text
    return result.markdown


def _write(path: Path, text: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    if not text.endswith("\n"):
        text += "\n"
    path.write_text(text, encoding="utf-8", newline="\n")
    return path


def save(result: ConversionResult, mode: OutputMode, out_dir: Path | None = None) -> Path:
    """Write one result and return the path it was saved to."""
    text = content_for(result, mode)
    return _write(target_path(result.source, mode, out_dir), text)


def merge(results: Sequence[ConversionResult]) -> str:
    """Join several results into one Markdown document, one section per source."""
    parts = ["# Merged by DocToMD", ""]
    for result in results:
        parts += [f"## File: {result.name}", "", result.markdown.strip(), ""]
    return "\n".join(parts)


def save_merged(
    results: Sequence[ConversionResult], mode: OutputMode, out_dir: Path, today: date | None = None
) -> Path:
    """Write all results into one file named DocToMD-merged-<date>.md (or .txt)."""
    if mode is OutputMode.RAW:
        raise RawModeError("Raw text cannot be merged; choose Markdown or Text")
    if not results:
        raise ValueError("Nothing to merge.")
    day = (today or date.today()).isoformat()
    path = unique_path(out_dir / f"DocToMD-merged-{day}{EXTENSIONS[mode]}")
    return _write(path, merge(results))
