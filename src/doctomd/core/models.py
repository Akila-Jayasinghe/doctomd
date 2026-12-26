"""Plain data types shared by the core, the services and the UI."""

from __future__ import annotations

import itertools
from dataclasses import dataclass, field
from enum import Enum
from pathlib import PurePath
from urllib.parse import urlparse

from doctomd.core.errors import FriendlyError


class OutputMode(Enum):
    """How a result is written to disk."""

    MD = "md"  # Markdown in a .md file
    TXT = "txt"  # the same Markdown in a .txt file
    RAW = "raw"  # code files only: the original code in a .txt file


class JobStatus(Enum):
    WAITING = "waiting"
    CONVERTING = "converting"
    DONE = "done"
    FAILED = "failed"
    CANCELLED = "cancelled"


def is_url(source: str) -> bool:
    """True for http:// and https:// addresses, False for file paths."""
    return urlparse(source).scheme in ("http", "https")


def display_name(source: str) -> str:
    """Short name for lists and headings: the file name, or the URL as given."""
    return source if is_url(source) else PurePath(source).name


@dataclass
class ConversionResult:
    """The outcome of converting one file or URL."""

    source: str  # file path or URL, as given
    markdown: str
    title: str | None = None
    is_code: bool = False
    raw_text: str | None = None  # original code, only for code files
    warning: str | None = None  # e.g. "probably a scanned PDF"

    @property
    def name(self) -> str:
        return display_name(self.source)


_job_ids = itertools.count(1)


@dataclass
class Job:
    """One item in the conversion queue."""

    source: str
    id: int = field(default_factory=lambda: next(_job_ids))
    status: JobStatus = JobStatus.WAITING
    result: ConversionResult | None = None
    error: FriendlyError | None = None

    @property
    def name(self) -> str:
        return display_name(self.source)
