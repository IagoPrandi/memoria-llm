"""Erro do armazenamento (PRD E1, §4 princípio 5 e §5.11)."""


class StorageError(Exception):
    """Falha do armazenamento; a mensagem traz o caminho e a regra violada.

    Nunca contém texto de `event` nem de `title`: só caminhos, nomes de coluna e regras.
    """
