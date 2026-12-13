"""Leitor da E5a (PRD E5a, §5.5, D-E5a-5): responde à pergunta com as `memory` de cada condição.

`succession` recebe só os `head`s; `flat` recebe os `head`s e as `memories` superadas. As duas
listas são por `id` crescente (ordem de ingestão), sem datas, e cada `memory` traz `title` e
`excerpts`. O *prompt* de sistema é o mesmo nas duas condições, e a mensagem só tem a data da
pergunta, as `memory` e a pergunta: o leitor nunca recebe a evidência nem a resposta esperada.
"""

from collections.abc import Collection
from dataclasses import dataclass

from llm_memory.evaluation.dataset import Question
from llm_memory.evaluation.minimal_consolidation import _block
from llm_memory.llm import LLMClient
from llm_memory.storage.store import Store

SUCCESSION = "succession"
FLAT = "flat"
CONDITIONS = (SUCCESSION, FLAT)
SYSTEM = (
    "Answer the user's question using only the memories below, which are what you remember about "
    "the user. Be brief: one short sentence with the answer. If the memories do not contain the "
    "answer, say you don't know."
)
SCHEMA = {
    "type": "object",
    "properties": {"answer": {"type": "string"}},
    "required": ["answer"],
    "additionalProperties": False,
}


@dataclass(frozen=True)
class Answer:
    text: str
    input_tokens: int
    output_tokens: int


def build_context(store: Store, condition: str, superseded_ids: Collection[int]) -> str:
    """Contexto da `condition`: `succession` só com os `head`s; `flat` com os `head`s e as
    `memories` `superseded_ids` (as que a consolidação superou). `ValueError` se a condição é
    desconhecida ou se um `id` superado não é uma `memory` fora da `surface`."""
    if condition not in CONDITIONS:
        raise ValueError(f"unknown condition {condition!r}")
    titles = dict(store.heads_list())
    if condition == FLAT:
        for memory_id in superseded_ids:
            memory = store.get_memory(memory_id)
            if memory is None or memory_id in titles:
                raise ValueError(f"memory {memory_id} is not a superseded memory")
            titles[memory_id] = memory.title
    return _block(store, titles, sorted(titles))


def answer_question(client: LLMClient, question: Question, context: str) -> Answer:
    """Uma chamada ao leitor; só `question.question_date` e `question.question` saem da pergunta."""
    message = (
        f"Today is {question.question_date}.\n\nMemories:\n{context}\n\n"
        f"Question: {question.question}"
    )
    reply = client.complete_json(
        system=SYSTEM, messages=[{"role": "user", "content": message}], schema=SCHEMA
    )
    return Answer(reply.data["answer"], reply.input_tokens, reply.output_tokens)
