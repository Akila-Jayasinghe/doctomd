from doctomd.core.models import ConversionResult, Job, JobStatus, display_name, is_url


def test_is_url() -> None:
    assert is_url("https://example.com")
    assert is_url("http://example.com")
    assert not is_url(r"C:\KDU\notes.pdf")
    assert not is_url("file:///C:/x.txt")


def test_display_name() -> None:
    assert display_name(r"C:\KDU\notes.pdf") in ("notes.pdf", r"C:\KDU\notes.pdf")
    assert display_name("folder/notes.pdf") == "notes.pdf"
    assert display_name("https://example.com/a") == "https://example.com/a"


def test_jobs_get_unique_ids_and_start_waiting() -> None:
    first, second = Job("a.pdf"), Job("b.pdf")
    assert first.id != second.id
    assert first.status is JobStatus.WAITING
    assert first.name == "a.pdf"


def test_result_name() -> None:
    assert ConversionResult(source="docs/a.docx", markdown="").name == "a.docx"
