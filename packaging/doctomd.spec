# PyInstaller build recipe for DocToMD.
# Build from the project root:  uv run pyinstaller packaging/doctomd.spec --noconfirm
# Output: dist/DocToMD/DocToMD.exe  (one-folder build)

from pathlib import Path

from PyInstaller.utils.hooks import collect_all, collect_data_files

ROOT = Path(SPECPATH).parent  # SPECPATH = the folder this file is in (packaging/)

datas = []
binaries = []
hiddenimports = []

# Packages that load files or modules at runtime that PyInstaller cannot see by itself:
#   magika          - the ONNX model MarkItDown uses to detect file types
#   markitdown      - converters imported inside try/except blocks
#   markitdown_code - our plugin
# collect_all also copies each package's metadata (entry points), which is how
# MarkItDown discovers plugins. Without it the plugin silently disappears.
for package in ("magika", "markitdown", "markitdown_code"):
    pkg_datas, pkg_binaries, pkg_hidden = collect_all(package)
    datas += pkg_datas
    binaries += pkg_binaries
    hiddenimports += pkg_hidden

# pdfminer reads character maps (CMaps) from data files when parsing PDFs.
datas += collect_data_files("pdfminer")

a = Analysis(
    [str(ROOT / "src" / "doctomd" / "__main__.py")],
    pathex=[str(ROOT / "src")],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    excludes=["tkinter", "matplotlib", "IPython", "pytest"],
    noarchive=False,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="DocToMD",
    console=False,  # no black console window behind the app
    upx=False,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    name="DocToMD",
    upx=False,
)
