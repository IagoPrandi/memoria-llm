"""Juiz da E5b/E7 (PRD E5b, §5.6, D-E5b-4; PRD E7, §5.4): uma chamada por pergunta, sem
diagnóstico da `surface`.

O juiz recebe a pergunta, a resposta esperada, a evidência e as quatro respostas do leitor sob os
rótulos `A`, `B`, `C` e `D` (ordem sorteada com semente fixa por pergunta, sem dizer a condição
de cada uma). Devolve o rótulo de cada condição e `asks_for`: se a pergunta pede o valor atual ou um
anterior.
"""

import random
from collections.abc import Mapping
from dataclasses import dataclass

from llm_memory.evaluation.answer import CONDITIONS
from llm_memory.evaluation.dataset import Question
from llm_memory.llm import LLMClient

LABELS = ("correct", "other_version", "wrong", "abstained")
ASKS_FOR = ("current", "previous")
SYSTEM = """You grade answers to a question about a fact that changed over time.
You get the question, the expected answer, the evidence (what the user said in an older and in a newer session) and four candidate answers A, B, C and D.
Label each answer against the expected answer:
- "correct": gives the value of the expected answer (mentioning the other value as history is still correct);
- "other_version": gives the other value of the same fact as the answer (the old value when the current one is expected, or the current value when the previous one is expected);
- "wrong": gives any other value, or lists both values without concluding;
- "abstained": says it does not know and gives no value.
An answer that points out a conflict but concludes with one value is labelled by the value it concludes with.
An answer that hedges but still names one value as its answer is labelled by that value.
If the expected answer says the information is not available, an answer that says it has no record of what the question asks about is "abstained" (the right answer), even when it also mentions a related fact the user did share (for example a different item, place or person than the question assumes); an answer that gives a value for what the question asks about is "wrong".
Also say whether the question asks for the current value or for a previous value (or compares the previous with the current): "current" or "previous"."""  # noqa: E501
_LABEL = {"type": "string", "enum": list(LABELS)}
SCHEMA = {
    "type": "object",
    "properties": {
        "label_a": _LABEL,
        "label_b": _LABEL,
        "label_c": _LABEL,
        "label_d": _LABEL,
        "asks_for": {"type": "string", "enum": list(ASKS_FOR)},
    },
    "required": ["label_a", "label_b", "label_c", "label_d", "asks_for"],
    "additionalProperties": False,
}


@dataclass(frozen=True)
class Verdict:
    labels: Mapping[str, str]  # condição -> rótulo
    asks_for: str  # `current` ou `previous`
    input_tokens: int
    output_tokens: int


def assignment(question_id: str) -> tuple[str, str, str, str]:
    """Condições sob os rótulos `(A, B, C, D)`; o sorteio só depende do `question_id`."""
    order = list(CONDITIONS)
    random.Random(question_id).shuffle(order)
    return order[0], order[1], order[2], order[3]


def judge_question(client: LLMClient, question: Question, answers: Mapping[str, str]) -> Verdict:
    """Julga as `answers` (condição -> texto) de `question`."""
    first, second, third, fourth = assignment(question.question_id)
    evidence = "\n".join(f"({turn.session} session) {turn.text}" for turn in question.evidence)
    message = (
        f"Question: {question.question}\nExpected answer: {question.answer}\n\n"
        f"Evidence:\n{evidence}\n\n"
        f"Answer A: {answers[first]}\nAnswer B: {answers[second]}\n"
        f"Answer C: {answers[third]}\nAnswer D: {answers[fourth]}"
    )
    reply = client.complete_json(
        system=SYSTEM, messages=[{"role": "user", "content": message}], schema=SCHEMA
    )
    data = reply.data
    return Verdict(
        labels={
            first: data["label_a"],
            second: data["label_b"],
            third: data["label_c"],
            fourth: data["label_d"],
        },
        asks_for=data["asks_for"],
        input_tokens=reply.input_tokens,
        output_tokens=reply.output_tokens,
    )
