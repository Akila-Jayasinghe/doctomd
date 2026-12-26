"""Start DocToMD.

DocToMD.exe                                  open the window
DocToMD.exe --selftest report.txt FILES...   convert FILES without a window (packaging test)
"""

from __future__ import annotations

import sys
from pathlib import Path

from markitdown import __version__ as markitdown_version

from doctomd.core.converter import ConversionService


def selftest(out_file: Path, files: list[Path]) -> int:
    """Convert files without a window and write a report. Used to test the packaged .exe."""
    service = ConversionService()
    lines = [f"MarkItDown {markitdown_version}"]
    failures = 0
    for path in files:
        try:
            text = service.convert_file(path).markdown
            lines.append(f"OK   {path.name}: {len(text)} chars | {text[:60]!r}")
        except Exception as exc:
            failures += 1
            lines.append(f"FAIL {path.name}: {type(exc).__name__}: {exc}")
    out_file.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return 1 if failures else 0


def main() -> int:
    if len(sys.argv) >= 3 and sys.argv[1] == "--selftest":
        return selftest(Path(sys.argv[2]), [Path(p) for p in sys.argv[3:]])

    from doctomd.app import run  # imported here so --selftest never loads Qt widgets

    return run()


if __name__ == "__main__":
    sys.exit(main())
