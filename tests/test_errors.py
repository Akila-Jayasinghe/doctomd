import pytest
import requests
from markitdown import (
    FileConversionException,
    MissingDependencyException,
    ResourceLimitExceeded,
    UnsupportedFormatException,
)

from doctomd.core.errors import InvalidURLError, RawModeError, to_friendly


@pytest.mark.parametrize(
    ("exc", "title"),
    [
        (ResourceLimitExceeded("too big"), "File too large or complex"),
        (UnsupportedFormatException("nope"), "File type not supported"),
        (MissingDependencyException("pdf"), "Support for this format is not installed"),
        (FileConversionException("bad"), "Could not read this file"),
        (InvalidURLError("x"), "Not a web address"),
        (RawModeError("x"), "Raw text is only for code files"),
        (FileNotFoundError("x"), "File not found"),
        (PermissionError("x"), "No permission"),
        (requests.exceptions.ConnectionError("offline"), "Could not download the page"),
        (requests.exceptions.Timeout("slow"), "Could not download the page"),
        (RuntimeError("boom"), "Unexpected error"),
    ],
)
def test_to_friendly_titles(exc: BaseException, title: str) -> None:
    friendly = to_friendly(exc)
    assert friendly.title == title
    assert friendly.message
    assert friendly.fix


def test_details_keep_the_technical_message() -> None:
    assert to_friendly(RuntimeError("boom")).details == "RuntimeError: boom"
