from pathlib import Path

import pytest

from doctomd.core.converter import ConversionService

FIXTURES = Path(__file__).parent / "fixtures"


@pytest.fixture(scope="session")
def service() -> ConversionService:
    """One ConversionService for the whole test run (creating MarkItDown takes a moment)."""
    return ConversionService()


@pytest.fixture
def fixture_path() -> Path:
    return FIXTURES
