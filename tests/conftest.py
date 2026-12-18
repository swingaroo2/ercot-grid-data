from pathlib import Path

import pytest

DEFAULT_DATA_FILE = Path(__file__).parent / "data_files" / "fuel_mix_2026-12-12.csv"


def pytest_addoption(parser):
    parser.addoption("--data-file", default=str(DEFAULT_DATA_FILE))


@pytest.fixture
def data_file(request):
    return Path(request.config.getoption("--data-file"))
