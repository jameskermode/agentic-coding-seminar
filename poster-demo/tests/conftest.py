import pathlib
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))


def pytest_configure(config):
    config.addinivalue_line("markers", "slow: needs the prepared ace-jax tree")


def _cache_state():
    d = pathlib.Path.home() / ".cache" / "ace-jax"
    return {str(p): p.stat().st_mtime_ns for p in d.rglob("*")} if d.exists() else {}


@pytest.fixture(scope="session", autouse=True)
def user_cache_untouched():
    """The demo must never write to the user's ace-jax cache (the trial did)."""
    before = _cache_state()
    yield
    assert _cache_state() == before, "something under ~/.cache/ace-jax changed during the tests"


@pytest.fixture(scope="session")
def tree():
    import bugs
    return bugs.prepare()
