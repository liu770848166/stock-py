"""Pytest 公共 fixtures。"""

import pytest

from stock_script.config import get_db_config


@pytest.fixture
def db_config():
    return get_db_config()
