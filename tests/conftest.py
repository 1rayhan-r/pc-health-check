import pytest

from pc_health_check.checks.base import Context
from pc_health_check.demo_data import GENERATED_AT, snapshot


@pytest.fixture
def demo_context() -> Context:
    return Context(True, GENERATED_AT, snapshot())


@pytest.fixture
def live_context() -> Context:
    return Context(False, GENERATED_AT)
