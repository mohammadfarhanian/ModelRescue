"""Allocate a free loopback TCP port for a disposable Compose project."""

import socket


def allocate_free_port():
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


if __name__ == "__main__":
    print(allocate_free_port())
