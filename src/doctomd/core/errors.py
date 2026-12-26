"""Turn any exception into a message a user can act on."""

from __future__ import annotations

from dataclasses import dataclass

import requests
from markitdown import (
    FileConversionException,
    MissingDependencyException,
    ResourceLimitExceeded,
    UnsupportedFormatException,
)


class InvalidURLError(ValueError):
    """The text given as a URL is not an http:// or https:// address."""


class RawModeError(ValueError):
    """Raw text output was requested for something that is not a code file."""


@dataclass(frozen=True)
class FriendlyError:
    title: str
    message: str
    fix: str
    details: str = ""  # technical text for "Copy technical details"


def to_friendly(exc: BaseException) -> FriendlyError:
    """Map an exception to a FriendlyError. Order matters: specific types come first."""
    details = f"{type(exc).__name__}: {exc}"

    if isinstance(exc, ResourceLimitExceeded):
        return FriendlyError(
            "File too large or complex",
            "This file is bigger or more complex than DocToMD can safely convert.",
            "Split it into smaller files, or convert only the pages you need.",
            details,
        )
    if isinstance(exc, UnsupportedFormatException):
        return FriendlyError(
            "File type not supported",
            "DocToMD does not know how to convert this type of file.",
            "Check the list of supported formats, or save the file as PDF, DOCX or TXT first.",
            details,
        )
    if isinstance(exc, MissingDependencyException):
        return FriendlyError(
            "Support for this format is not installed",
            "A component needed for this file type is missing.",
            "Reinstall DocToMD. If you run from source, run `uv sync`.",
            details,
        )
    if isinstance(exc, FileConversionException):
        return FriendlyError(
            "Could not read this file",
            "The file may be damaged, password-protected, or not what its extension says.",
            "Open it in its usual app to check it, then save a fresh copy and try again.",
            details,
        )
    if isinstance(exc, InvalidURLError):
        return FriendlyError(
            "Not a web address",
            "Only links starting with http:// or https:// can be converted.",
            "Copy the full address from the browser's address bar.",
            details,
        )
    if isinstance(exc, RawModeError):
        return FriendlyError(
            "Raw text is only for code files",
            "Raw text keeps the original code, so it only works for code files.",
            "Choose Markdown (.md) or Text (.txt) for documents.",
            details,
        )
    if isinstance(exc, FileNotFoundError):
        return FriendlyError(
            "File not found",
            "The file was moved, renamed or deleted after it was added.",
            "Remove it from the list and add it again.",
            details,
        )
    if isinstance(exc, PermissionError):
        return FriendlyError(
            "No permission",
            "Windows did not allow DocToMD to read or write this file.",
            "Close the file in other apps, or choose a different output folder.",
            details,
        )
    if isinstance(exc, requests.exceptions.RequestException):
        return FriendlyError(
            "Could not download the page",
            "The web page could not be reached.",
            "Check your internet connection and the address, then try again.",
            details,
        )
    return FriendlyError(
        "Unexpected error",
        "Something went wrong that DocToMD did not expect.",
        "Copy the technical details and report the problem on GitHub.",
        details,
    )
