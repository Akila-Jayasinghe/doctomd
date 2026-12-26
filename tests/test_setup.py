from markitdown import MarkItDown


def test_code_plugin_converts_python(tmp_path):
    src = tmp_path / "hello.py"
    src.write_text('print("hi")\n', encoding="utf-8")
    result = MarkItDown(enable_plugins=True).convert_local(str(src))
    assert "```python" in result.markdown


def test_qt_window_starts(qtbot):
    from PySide6.QtWidgets import QLabel

    label = QLabel("DocToMD")
    qtbot.addWidget(label)
    label.show()
    assert label.isVisible()
