from dataclasses import dataclass

import pytest
from support import add_event, root, supersede

from llm_memory.storage import Layout, Store


@pytest.fixture(autouse=True)
def _network_blocked(block_network):
    """Nenhum teste da `consolidation` toca a rede."""


@pytest.fixture
def store(tmp_path):
    with Store.open(Layout(tmp_path / "dados")) as opened:
        yield opened


@dataclass(frozen=True)
class World:
    """Estado consolidado antes do lote: `car` e `chess` são `head`s sem `previous`; `home` é
    `head` com `previous = home_old` (uma `memory` das `depths`).

    `event` tem as `memory` novas `n1` e `n2` (`pending`).
    """

    car: int
    home_old: int
    home: int
    chess: int
    event: int
    n1: int
    n2: int


@pytest.fixture
def world(store) -> World:
    car = root(store, "The user drives a Honda Civic.", "my Honda Civic")
    home_old = root(store, "The user lives in Rio.", "I live in Rio")
    home = supersede(store, home_old, "The user moved to Santos.", "we moved to Santos")
    chess = root(store, "The user plays chess.", "I play chess")
    event, (n1, n2) = add_event(
        store,
        [
            ("The user now drives a Toyota Corolla.", "I now drive a Toyota Corolla"),
            ("The user started learning Python.", "I started learning Python"),
        ],
    )
    return World(car, home_old, home, chess, event, n1, n2)
