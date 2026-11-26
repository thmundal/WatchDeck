import os
import socket
import tempfile
from pathlib import Path

import pytest

_tmp = Path(tempfile.mkdtemp(prefix="watchdeck-test-"))
os.environ["DB_PATH"] = str(_tmp / "test.db")
os.environ["TMDB_API_KEY"] = ""


_LOOPBACK_HOSTS = {"", "localhost", "127.0.0.1", "::1"}


def _is_loopback(address) -> bool:
    """Return True for local socketpair/self-pipe traffic, allowed in tests."""
    if address is None:
        return True
    if isinstance(address, str):
        return address in _LOOPBACK_HOSTS or address.startswith("127.")
    if isinstance(address, (tuple, list)) and address:
        return _is_loopback(address[0])
    return False


def _blocked(*args, **kwargs):
    raise RuntimeError("network access is disabled in tests")


def _guard_callable(original):
    def guarded(*args, **kwargs):
        address = args[0] if args else kwargs.get("address", kwargs.get("host"))
        if _is_loopback(address):
            return original(*args, **kwargs)
        return _blocked(*args, **kwargs)

    return guarded


def _guard_method(original):
    def guarded(self, address, *args, **kwargs):
        if _is_loopback(address):
            return original(self, address, *args, **kwargs)
        return _blocked(address, *args, **kwargs)

    return guarded


@pytest.fixture(autouse=True)
def _block_network(monkeypatch):
    """Fail loudly if a test reaches an external host.

    External services (JustWatch, TMDB, custom providers) are always stubbed at
    the app boundary. Loopback traffic is allowed because Windows implements
    ``asyncio`` event-loop self-pipes with a local TCP socketpair.
    """

    monkeypatch.setattr(socket, "getaddrinfo", _guard_callable(socket.getaddrinfo))
    monkeypatch.setattr(socket, "create_connection", _guard_callable(socket.create_connection))
    monkeypatch.setattr(socket.socket, "connect", _guard_method(socket.socket.connect))
    monkeypatch.setattr(socket.socket, "connect_ex", _guard_method(socket.socket.connect_ex))
