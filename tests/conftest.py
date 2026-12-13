"""Fixture compartilhada: a rede bloqueada (PRD E2, §5.10, RNF-02)."""

import socket

import pytest


class NetworkBlockedError(RuntimeError):
    """Um teste tentou abrir uma conexão de rede."""


@pytest.fixture
def block_network(monkeypatch):
    def refuse(*args, **kwargs):
        raise NetworkBlockedError("network access is blocked in tests")

    monkeypatch.setattr(socket.socket, "connect", refuse)
    monkeypatch.setattr(socket, "create_connection", refuse)
