# Developer notes

## Packaging (phase 0 spike)

- Build: `uv run pyinstaller packaging/doctomd.spec --noconfirm` → `dist/DocToMD/DocToMD.exe`
- Build size: ___ MB (one-folder, Windows, PySide6-essentials)
- Spec needs `collect_all` for `magika`, `markitdown`, `markitdown_code`, plus pdfminer data files.
- Without `collect_all("markitdown_code")` the plugin's entry point is missing and code files are not fenced.
- Self-test: `DocToMD.exe --selftest report.txt <files...>` (exit code 0 = all OK).
- Tested on: this laptop with Python hidden from PATH ✅ / another PC: ___
- Largest parts of the bundle: PySide6, speech_recognition, onnxruntime, numpy, pandas.
  Revisit in phase 4 (e.g. drop audio transcription if the installer is too big).
