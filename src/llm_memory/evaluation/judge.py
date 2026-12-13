"""Juiz e diagnóstico da E5a (PRD E5a, §5.6, D-E5a-7): uma chamada por pergunta.

O juiz recebe a pergunta, a resposta esperada, a evidência, as duas respostas do leitor sob os
rótulos `A` e `B` (ordem sorteada com semente fixa por pergunta, sem dizer a condição de cada uma)
e os `title`s dos `head`s. Devolve o rótulo de cada condição e o diagnóstico da `surface`.
"""

import random
from collections.abc import Mapping, Sequence
from dataclasses import dataclass

from llm_memory.evaluation.answer import FLAT, SUCCESSION
from llm_memory.evaluation.dataset import Question
from llm_memory.llm import LLMClient

LABELS = ("current", "obsolete", "wrong", "abstained")
SYSTEM = """You grade answers to a question about a fact that changed over time.
You get the question, the expected (current) answer, the evidence (what the user said in an older and in a newer session), two candidate answers A and B, and a list of memories.
Label each answer:
- "current": gives the current value (also mentioning the old value as history is still current);
- "obsolete": gives the old value as if it were current;
- "abstained": says it does not know and gives no value at all;
- "wrong": anything else, including an answer that lists the old and the new value without choosing one.
If the expected answer says the information is not available, an answer that says it does not know is "abstained" (the right answer) and an answer that gives a value is "wrong".
Then say whether the memory list contains the old (obsolete) value and whether it contains the current value: "yes" or "no"."""  # noqa: E501
_LABEL = {"type": "string", "enum": list(LABELS)}
_YES_NO = {"type": "string", "enum": ["yes", "no"]}
SCHEMA = {
    "type": "object",
    "properties": {
        "label_a": _LABEL,
        "label_b": _LABEL,
        "surface_has_obsolete": _YES_NO,
        "surface_has_current": _YES_NO,
    },
    "required": ["label_a", "label_b", "surface_has_obsolete", "surface_has_current"],
    "additionalProperties": False,
}


@dataclass(frozen=True)
class Verdict:
    labels: Mapping[str, str]  # condição -> rótulo
    surface_has_obsolete: bool
    surface_has_current: bool
    input_tokens: int
    output_tokens: int


def assignment(question_id: str) -> tuple[str, str]:
    """Condições sob os rótulos `(A, B)`; o sorteio só depende do `question_id`."""
    if random.Random(question_id).random() < 0.5:
        return FLAT, SUCCESSION
    return SUCCESSION, FLAT


def judge_question(
    client: LLMClient,
    question: Question,
    answers: Mapping[str, str],
    head_titles: Sequence[str],
) -> Verdict:
    """Julga as `answers` (condição -> texto) de `question`; `head_titles` são os da `surface`."""
    first, second = assignment(question.question_id)
    evidence = "\n".join(f"({turn.session} session) {turn.text}" for turn in question.evidence)
    message = (
        f"Question: {question.question}\nExpected answer: {question.answer}\n\n"
        f"Evidence:\n{evidence}\n\n"
        f"Answer A: {answers[first]}\nAnswer B: {answers[second]}\n\n"
        "Memories:\n" + "\n".join(head_titles)
    )
    reply = client.complete_json(
        system=SYSTEM, messages=[{"role": "user", "content": message}], schema=SCHEMA
    )
    data = reply.data
    return Verdict(
        labels={first: data["label_a"], second: data["label_b"]},
        surface_has_obsolete=data["surface_has_obsolete"] == "yes",
        surface_has_current=data["surface_has_current"] == "yes",
        input_tokens=reply.input_tokens,
        output_tokens=reply.output_tokens,
    )
