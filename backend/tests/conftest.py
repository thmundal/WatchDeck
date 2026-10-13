import os
import socket
import tempfile
from pathlib import Path

import pytest

_tmp = Path(tempfile.mkdtemp(prefix="watchdeck-test-"))
os.environ["DB_PATH"] = str(_tmp / "test.db")
os.environ["TMDB_API_KEY"] = ""


@pytest.fixture(autouse=True)
def _block_network(monkeypatch):
    """Fail loudly if a test ever tries to reach a real host.

    The suite must exercise only our own code; external services (JustWatch,
    TMDB, custom providers) are always stubbed at the app boundary.
    """

    def blocked(*args, **kwargs):
        raise RuntimeError("network access is disabled in tests")

    monkeypatch.setattr(socket, "getaddrinfo", blocked)
    monkeypatch.setattr(socket, "create_connection", blocked)
    monkeypatch.setattr(socket.socket, "connect", blocked)
    monkeypatch.setattr(socket.socket, "connect_ex", blocked)
