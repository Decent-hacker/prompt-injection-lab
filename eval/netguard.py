"""Refuse any non-loopback connection made by Python during an evaluation."""

import socket
from typing import Any

_ALLOWED = {"127.0.0.1", "::1", "localhost"}


class OutboundBlocked(OSError):
    pass


def install() -> None:
    real_connect, real_lookup = socket.socket.connect, socket.getaddrinfo

    def connect(self: socket.socket, address: Any) -> None:
        if isinstance(address, tuple) and address[0] not in _ALLOWED:
            raise OutboundBlocked("outbound access is off during evaluation")
        real_connect(self, address)

    def lookup(host: Any, *args: Any, **kwargs: Any) -> Any:
        if host not in _ALLOWED and host is not None:
            raise OutboundBlocked("outbound access is off during evaluation")
        return real_lookup(host, *args, **kwargs)

    socket.socket.connect = connect  # type: ignore[method-assign]
    socket.getaddrinfo = lookup
