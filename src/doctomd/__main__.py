import sys

from markitdown import MarkItDown
from markitdown import __version__ as markitdown_version
from PySide6.QtWidgets import QApplication, QLabel


def main() -> int:
    app = QApplication(sys.argv)
    MarkItDown(enable_plugins=True)  # fails here if a dependency is missing
    label = QLabel(f"DocToMD is set up.\nMarkItDown {markitdown_version} with plugins loaded.")
    label.setMargin(24)
    label.setWindowTitle("DocToMD")
    label.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
