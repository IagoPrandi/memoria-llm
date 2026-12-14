"""Passo 2 da `consolidation` (PRD E3, §5.4; RF-09): os caminhos dos candidatos escolhidos.

Para cada Nᵢ com relacionados, cada candidato H vira um caminho de `path_to_root` (de H, o
`CURRENT`, até a raiz, as `OLDER`), com `title` e `excerpts` de cada nó. O que foi mostrado a Nᵢ
(os `head`s e as `memory` das `depths`) é o que a conferência da §5.5 aceita como `target`.
"""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass

from llm_memory.consolidation.candidates import Node, format_node, load_node
from llm_memory.storage.store import Store


@dataclass(frozen=True)
class Tree:
    """O que a chamada 2 mostra a uma Nᵢ: ela e os caminhos (cada um: `head`, depois `depths`)."""

    new: Node
    paths: tuple[tuple[Node, ...], ...]

    @property
    def heads(self) -> frozenset[int]:
        """Os `head`s (`CURRENT`) mostrados: alvos válidos de `merge` e `supersede`."""
        return frozenset(path[0].id for path in self.paths)

    @property
    def depths(self) -> frozenset[int]:
        """As `memory` das `depths` (`OLDER`) mostradas: alvos válidos de `branch`/`late_event`."""
        return frozenset(node.id for path in self.paths for node in path[1:])

    @property
    def shown(self) -> frozenset[int]:
        return self.heads | self.depths


def build_trees(
    store: Store, batch: Sequence[Node], related: Mapping[int, Sequence[int]]
) -> list[Tree]:
    """Uma `Tree` por Nᵢ com relacionados, na ordem do lote."""
    return [
        Tree(
            node,
            tuple(
                tuple(load_node(store, memory_id) for memory_id in store.path_to_root(head_id))
                for head_id in related[node.id]
            ),
        )
        for node in batch
        if related.get(node.id)
    ]


def _path_lines(path: Sequence[Node]) -> list[str]:
    lines = []
    for depth, node in enumerate(path):
        label = "    CURRENT " if depth == 0 else "    " + "  " * depth + "OLDER "
        lines.append(label + format_node(node).replace("\n", "\n    " + "  " * depth))
    return lines


def call_2_message(trees: Sequence[Tree]) -> str:
    """Cada Nᵢ com as suas árvores, no formato medido na M3.1 (`CURRENT` e `OLDER` indentadas)."""
    parts = []
    for tree in trees:
        lines = ["NEW " + format_node(tree.new), "  related trees:"]
        for path in tree.paths:
            lines.extend(_path_lines(path))
        parts.append("\n".join(lines))
    return (
        "\n\n".join(parts)
        + "\n\nReturn one decision per new memory, using the numbers in brackets as ids."
    )
