import socket

import pytest


def test_loopback_resolution_is_allowed():
    assert socket.getaddrinfo("localhost", 80)
    assert socket.getaddrinfo("127.0.0.1", 80)


def test_external_resolution_is_blocked():
    with pytest.raises(RuntimeError, match="network access is disabled in tests"):
        socket.getaddrinfo("example.com", 80)


def test_loopback_connect_is_allowed():
    """Windows asyncio self-pipes use a local TCP connect(); don't block those."""
    listener = socket.socket()
    listener.bind(("127.0.0.1", 0))
    listener.listen(1)
    client = socket.socket()
    server = None
    try:
        client.connect(listener.getsockname())
        server, _ = listener.accept()
        client.sendall(b"x")
        assert server.recv(1) == b"x"
    finally:
        client.close()
        if server is not None:
            server.close()
        listener.close()
