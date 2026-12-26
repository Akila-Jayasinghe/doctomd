from doctomd.core.postprocess import stats


def test_stats_counts() -> None:
    result = stats("Hello DocToMD world")  # 19 characters, 3 words
    assert result.characters == 19
    assert result.words == 3
    assert result.tokens == 5  # ceil(19 / 4)


def test_stats_empty() -> None:
    assert stats("").tokens == 0


def test_summary_text() -> None:
    assert stats("a" * 4000).summary() == "4,000 characters · 1 words · about 1,000 tokens"
