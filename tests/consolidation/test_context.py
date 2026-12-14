"""Passo 2 (PRD E3, M3.3.2): os caminhos dos candidatos escolhidos, com `excerpts`."""

from support import DECIDED_AT, LINKED_BY, MODEL, add_event

from llm_memory.consolidation.candidates import Node, load_batch
from llm_memory.consolidation.context import Tree, build_trees, call_2_message


def test_a_tree_has_one_path_per_related_head_from_current_to_the_root(store, world):
    batch = load_batch(store, world.event)

    trees = build_trees(store, batch, {world.n1: (world.home, world.car), world.n2: ()})

    assert len(trees) == 1  # n2 não tem relacionados: não há árvore, nem chamada para ela
    tree = trees[0]
    assert tree.new == batch[0]
    assert [[node.id for node in path] for path in tree.paths] == [
        [world.home, world.home_old],
        [world.car],
    ]
    assert tree.paths[0][1].excerpts == ("I live in Rio",)
    assert tree.heads == {world.home, world.car}
    assert tree.depths == {world.home_old}
    assert tree.shown == {world.home, world.home_old, world.car}


def test_depths_shared_by_two_paths_are_listed_once(store, world):
    _, (sibling,) = add_event(store, [("The user lives near the beach.", "near the beach")])
    store.record_branch(
        sibling, world.home_old, linked_by=LINKED_BY, model=MODEL, decided_at=DECIDED_AT
    )
    batch = load_batch(store, world.event)

    (tree,) = build_trees(store, batch, {world.n1: (world.home, sibling)})

    assert tree.depths == {world.home_old}
    assert [path[-1].id for path in tree.paths] == [world.home_old, world.home_old]


def test_a_head_is_never_in_the_depths_of_its_tree(store, world):
    batch = load_batch(store, world.event)

    (tree,) = build_trees(store, batch, {world.n2: (world.home, world.car)})

    assert tree.heads & tree.depths == frozenset()


def test_call_2_message_shows_current_and_older_with_their_excerpts(store, world):
    batch = load_batch(store, world.event)
    trees = build_trees(store, batch, {world.n1: (world.home, world.car), world.n2: (world.chess,)})

    assert call_2_message(trees) == (
        f"NEW [{world.n1}] The user now drives a Toyota Corolla.\n"
        "    excerpts: I now drive a Toyota Corolla\n"
        "  related trees:\n"
        f"    CURRENT [{world.home}] The user moved to Santos.\n"
        "        excerpts: we moved to Santos\n"
        f"      OLDER [{world.home_old}] The user lives in Rio.\n"
        "          excerpts: I live in Rio\n"
        f"    CURRENT [{world.car}] The user drives a Honda Civic.\n"
        "        excerpts: my Honda Civic\n"
        "\n"
        f"NEW [{world.n2}] The user started learning Python.\n"
        "    excerpts: I started learning Python\n"
        "  related trees:\n"
        f"    CURRENT [{world.chess}] The user plays chess.\n"
        "        excerpts: I play chess\n"
        "\nReturn one decision per new memory, using the numbers in brackets as ids."
    )


def test_tree_properties_come_from_the_paths_alone():
    tree = Tree(Node(1, "n", ("e",)), ((Node(2, "h", ()), Node(3, "o", ())),))

    assert (tree.heads, tree.depths, tree.shown) == ({2}, {3}, {2, 3})
