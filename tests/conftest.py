import os
import sys
import tempfile
from pathlib import Path

import pytest

# Isolated, offline test environment – must be set before the app is imported.
_TMP = tempfile.mkdtemp(prefix="krishi-test-")
os.environ["DATABASE_PATH"] = str(Path(_TMP) / "test.db")
os.environ["NASA_CACHE_DIR"] = str(Path(_TMP) / "nasa_cache")
os.environ["NASA_LIVE_FETCH"] = "false"
os.environ["NASA_API_KEY"] = ""
os.environ["JWT_SECRET"] = "test-secret-" + "x" * 40
os.environ["APP_ENV"] = "test"

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from fastapi.testclient import TestClient  # noqa: E402

from backend.core.security import login_failures, phone_failures, signup_attempts  # noqa: E402
from backend.main import app  # noqa: E402


@pytest.fixture(scope="session")
def client():
    with TestClient(app) as c:
        yield c


@pytest.fixture(autouse=True)
def _reset_limits():
    login_failures._events.clear()
    phone_failures._events.clear()
    signup_attempts._events.clear()
    yield


@pytest.fixture
def fresh_client():
    """A client with its own cookie jar (a different browser)."""
    with TestClient(app) as c:
        yield c
