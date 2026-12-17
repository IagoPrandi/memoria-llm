"""Juiz da E5b/E7 (PRD E5b, §5.6, D-E5b-4; PRD E7, §5.4): uma chamada por pergunta, sem
diagnóstico da `surface`.

O juiz recebe a pergunta, a resposta esperada, a evidência e as respostas das condições que
rodaram (quatro, ou menos se uma ficou `not_run`, M9.4.3; até seis com `compacted` e
`raw_truncated`, M9.5; sete com `rag`, M11.3) sob os rótulos `A`, `B`, … (ordem
sorteada com semente fixa por pergunta, sem dizer a condição de cada uma). Devolve o rótulo de cada
condição e `asks_for`: se a pergunta pede o valor atual ou um anterior.
"""

import random
from collections.abc import Mapping, Sequence
from dataclasses import dataclass

from llm_memory.evaluation.answer import ALL_CONDITIONS, CONDITIONS
from llm_memory.evaluation.dataset import Question
from llm_memory.llm import LLMClient

LABELS = ("correct", "other_version", "wrong", "abstained")
ASKS_FOR = ("current", "previous")
_SYSTEM = """You grade answers to a question about a fact that changed over time.
You get the question, the expected answer, the evidence (what the user said in an older and in a newer session) and {answers}.
Label each answer against the expected answer:
- "correct": gives the value of the expected answer (mentioning the other value as history is still correct);
- "other_version": gives the other value of the same fact as the answer (the old value when the current one is expected, or the current value when the previous one is expected);
- "wrong": gives any other value, or lists both values without concluding;
- "abstained": says it does not know and gives no value.
An answer that points out a conflict but concludes with one value is labelled by the value it concludes with.
An answer that hedges but still names one value as its answer is labelled by that value.
If the expected answer says the information is not available, an answer that says it has no record of what the question asks about is "abstained" (the right answer), even when it also mentions a related fact the user did share (for example a different item, place or person than the question assumes); an answer that gives a value for what the question asks about is "wrong".
Also say whether the question asks for the current value or for a previous value (or compares the previous with the current): "current" or "previous"."""  # noqa: E501
_ANSWERS = {  # o texto do juiz só muda no número de respostas
    1: "one candidate answer A",
    2: "two candidate answers A and B",
    3: "three candidate answers A, B and C",
    4: "four candidate answers A, B, C and D",
    5: "five candidate answers A, B, C, D and E",
    6: "six candidate answers A, B, C, D, E and F",
    7: "seven candidate answers A, B, C, D, E, F and G",
}
_LETTERS = "abcdefg"
_LABEL = {"type": "string", "enum": list(LABELS)}


def system_for(count: int) -> str:
    """Texto do juiz para `count` respostas (1 a 7); com quatro é o da E8."""
    return _SYSTEM.format(answers=_ANSWERS[count])


def schema_for(count: int) -> dict:
    """Esquema da resposta do juiz com um rótulo por resposta (`label_a`, …) e `asks_for`."""
    labels = [f"label_{letter}" for letter in _LETTERS[:count]]
    return {
        "type": "object",
        "properties": {
            **dict.fromkeys(labels, _LABEL),
            "asks_for": {"type": "string", "enum": list(ASKS_FOR)},
        },
        "required": [*labels, "asks_for"],
        "additionalProperties": False,
    }


SYSTEM = system_for(4)
SCHEMA = schema_for(4)


@dataclass(frozen=True)
class Verdict:
    labels: Mapping[str, str]  # condição -> rótulo
    asks_for: str  # `current` ou `previous`
    input_tokens: int
    output_tokens: int


def assignment(question_id: str, conditions: Sequence[str] = CONDITIONS) -> tuple[str, ...]:
    """`conditions` sob os rótulos `(A, B, …)`; o sorteio só depende do `question_id` e das
    condições (na ordem de `CONDITIONS`), e com as quatro é o da E8."""
    order = list(conditions)
    random.Random(question_id).shuffle(order)
    return tuple(order)


def judge_question(client: LLMClient, question: Question, answers: Mapping[str, str]) -> Verdict:
    """Julga as `answers` (condição -> texto, só as das condições que rodaram) de `question`;
    `ValueError` se `answers` tem condição desconhecida ou nenhuma resposta."""
    conditions = [condition for condition in ALL_CONDITIONS if condition in answers]
    if not conditions or len(conditions) != len(answers):
        raise ValueError("answers must hold one to seven known conditions")
    order = assignment(question.question_id, conditions)
    evidence = "\n".join(f"({turn.session} session) {turn.text}" for turn in question.evidence)
    listed = "\n".join(
        f"Answer {letter.upper()}: {answers[condition]}"
        for letter, condition in zip(_LETTERS, order, strict=False)
    )
    message = (
        f"Question: {question.question}\nExpected answer: {question.answer}\n\n"
        f"Evidence:\n{evidence}\n\n{listed}"
    )
    reply = client.complete_json(
        system=system_for(len(order)),
        messages=[{"role": "user", "content": message}],
        schema=schema_for(len(order)),
    )
    data = reply.data
    return Verdict(
        labels={
            condition: data[f"label_{letter}"]
            for letter, condition in zip(_LETTERS, order, strict=False)
        },
        asks_for=data["asks_for"],
        input_tokens=reply.input_tokens,
        output_tokens=reply.output_tokens,
    )
