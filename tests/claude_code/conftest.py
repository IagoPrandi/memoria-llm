import pytest


@pytest.fixture(autouse=True)
def _network_blocked(block_network):
    """Nenhum teste do `claude_code` toca a rede."""
