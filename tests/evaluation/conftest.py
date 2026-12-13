import pytest


@pytest.fixture(autouse=True)
def _network_blocked(block_network):
    """Nenhum teste da `evaluation` toca a rede."""
