"""Texto do hook que não pode importar o `harness` (ele carrega a API, segundos; PRD E10, §5.4).

`CHECK` repete o de `harness.py` (princípio 2: um texto só); `tests/claude_code/test_hooks.py`
prova que os dois são iguais.
"""

CHECK = (
    "Before I accept it, check your answer against the question. Does every part of it answer "
    "exactly what was asked, as stated by the memories or events you opened? Keep the ordinary "
    "meaning of the user's own words (a solo project is one the user leads; a kit used in a "
    'diorama is a kit; "last month" said recently is within the last month). If the '
    "information asked is not in what you opened, search further as the instructions say (the "
    "events, then `previous`, version after version). Change the answer only if an opened memory "
    "or event contradicts it or the fact asked is not there at all; do not turn a definite count "
    "into a range or a doubt. Then give only your final answer."
)
