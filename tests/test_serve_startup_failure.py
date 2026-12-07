"""A payload server that cannot bind must say so at once.

uvicorn calls ``sys.exit()`` when a bind fails, which raises ``SystemExit``.
That is a ``BaseException``, so the server thread's ``except Exception``
never saw it: the exception escaped as an unhandled thread exception (pytest
reported a ``PytestUnhandledThreadExceptionWarning`` for it) and ``start()``
sat out its full ten-second deadline before reporting a failure the operating
system had already returned instantly.
"""

import socket
import time

import pytest

from pistudio.serve.server import PayloadServer


@pytest.fixture
def occupied_port():
    """Hold a port open for the duration of a test."""
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    sock.bind(("127.0.0.1", 0))
    sock.listen(1)
    try:
        yield sock.getsockname()[1]
    finally:
        sock.close()


class TestBindFailureSurfaces:
    def test_raises_rather_than_reporting_success(self, occupied_port):
        server = PayloadServer(port=occupied_port)
        with pytest.raises(RuntimeError):
            server.start()

    def test_names_the_address_it_could_not_bind(self, occupied_port):
        server = PayloadServer(port=occupied_port)
        with pytest.raises(RuntimeError, match=str(occupied_port)):
            server.start()

    def test_chains_the_underlying_cause(self, occupied_port):
        """The SystemExit is preserved, not swallowed into a bare message."""
        server = PayloadServer(port=occupied_port)
        with pytest.raises(RuntimeError) as excinfo:
            server.start()
        assert isinstance(excinfo.value.__cause__, SystemExit)

    def test_fails_fast_instead_of_waiting_out_the_deadline(self, occupied_port):
        """The bind error is known immediately; waiting 10s for it is the bug.

        The ceiling is deliberately loose -- this asserts the deadline is no
        longer being waited out, not a particular latency.
        """
        server = PayloadServer(port=occupied_port)
        started = time.monotonic()
        with pytest.raises(RuntimeError):
            server.start()
        assert time.monotonic() - started < 3.0

    def test_leaves_no_server_running(self, occupied_port):
        """The failed attempt must not leave a server behind.

        Only ``is_running`` is asserted, not thread liveness: start() now
        returns as soon as the error is published, which can be fractionally
        before the thread finishes unwinding. Joining asserts the thread does
        not outlive the failure without depending on that ordering.
        """
        server = PayloadServer(port=occupied_port)
        with pytest.raises(RuntimeError):
            server.start()
        assert not server.is_running
        assert server._thread is not None
        server._thread.join(timeout=5.0)
        assert not server._thread.is_alive()

    def test_a_second_attempt_reports_the_same_way(self, occupied_port):
        """State from the failed attempt must not make a retry look running."""
        server = PayloadServer(port=occupied_port)
        for _ in range(2):
            with pytest.raises(RuntimeError):
                server.start()
