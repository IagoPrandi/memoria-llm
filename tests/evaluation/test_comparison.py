"""Resumo pareado da E11 (PRD E11, M11.3.2): Wilson, McNemar exato, p90, custo e latência; os
números esperados foram calculados à mão (comentários) com resultados de exemplo."""

import pytest

from llm_memory.evaluation.answer import AGENT_CHECKED, COMPACTED, FLAT_DATED, RAG
from llm_memory.evaluation.comparison import (
    ANSWERED,
    build,
    comparison_lines,
    mcnemar_exact,
    percentile_90,
    wilson,
)
from llm_memory.evaluation.run import NOT_RUN

CONDITIONS = (AGENT_CHECKED, FLAT_DATED, RAG)
TEMPORAL, MULTI, SEEN = "temporal-reasoning", "multi-session", "knowledge-update"


def test_wilson_of_15_out_of_20_is_the_hand_calculated_interval():
    # p = 0,75; n = 20; z = 1,96: centro 0,8460 / 1,19208; meia largura 1,96 × 0,108518 / 1,19208
    low, high = wilson(15, 20)
    assert low == pytest.approx(0.5313, abs=1e-4)
    assert high == pytest.approx(0.8881, abs=1e-4)


def test_wilson_is_kept_inside_zero_and_one_and_is_empty_without_answers():
    assert wilson(0, 5) == pytest.approx((0.0, 0.4345), abs=1e-4)
    assert wilson(5, 5)[1] == 1.0
    assert wilson(0, 0) is None


@pytest.mark.parametrize(
    ("first", "second", "expected"),
    [
        (6, 0, 0.03125),  # 2 × (1/64)
        (3, 1, 0.625),  # 2 × (1 + 4) / 16
        (0, 6, 0.03125),
        (2, 2, 1.0),  # a cauda passa de 0,5: limitado a 1
        (0, 0, 1.0),  # sem discordantes
        (5, 0, 0.0625),  # 2 × (1/32)
    ],
)
def test_mcnemar_exact_is_the_two_sided_binomial_over_the_discordant_pairs(first, second, expected):
    assert mcnemar_exact(first, second) == pytest.approx(expected)


def test_the_p90_is_the_nearest_rank_value():
    assert percentile_90([5, 1, 3]) == 5  # ceil(0,9 × 3) = 3.º menor
    assert percentile_90(list(range(1, 11))) == 9  # ceil(9) = 9.º menor de 10
    assert percentile_90([4.0]) == 4.0
    assert percentile_90([]) is None


def entry(label, cost, tokens, reader, *, status=ANSWERED, retrieval=None, embeddings=None):
    data = {"status": status, "label": label}
    if status == ANSWERED:
        data |= {
            "cost_usd": cost,
            "input_tokens": tokens,
            "latency_seconds": {"retrieval": retrieval, "reader": reader, "judge": 0.25},
        }
    if embeddings is not None:
        data["embeddings"] = embeddings
    return data


def make_result(
    question_id, question_type, labels, rag_embeddings, retrieval, reader, *, abstention=False
):
    """`labels` = (agent_checked, flat_dated, rag); `None` no `flat_dated` é `not_run`."""
    checked, flat, rag = labels
    return {
        "question_id": question_id,
        "question_type": question_type,
        "is_abstention": abstention,
        "stages": {
            "extraction": {"cost_usd": 3e-5},
            "consolidation": {"cost_usd": 6e-4},
            "judge": {"cost_usd": 1.5e-5},
        },
        "compaction": {"cost_usd": 0.0},
        "conditions": {
            AGENT_CHECKED: entry(checked, 0.0009, 300, reader),
            FLAT_DATED: (
                entry(flat, 0.0003, 100, reader)
                if flat is not None
                else entry(None, 0, 0, 0, status=NOT_RUN)
            ),
            RAG: entry(
                rag,
                0.0003,
                100,
                reader,
                retrieval=retrieval,
                embeddings={
                    "cost_usd": rag_embeddings,
                    "api_cost_usd": None,
                    "prompt_tokens": 10,
                    "concurrency": 2,
                },
            ),
        },
    }


C, W = "correct", "wrong"
RESULTS = [  # rótulos: (agent_checked, flat_dated, rag); `embeddings`, recuperação e leitor
    make_result("q1", TEMPORAL, (C, W, C), 0.001, 0.9, 2.0),
    make_result("q2", TEMPORAL, (C, W, W), 0.002, None, 4.0),  # vetor do cache: sem latência
    make_result("q3", MULTI, (W, C, C), 0.006, 1.5, 3.0),
    make_result("q4", TEMPORAL, (W, None, C), 0.0, 1.1, 1.0),  # `flat_dated` não rodou
    make_result("q5", SEEN, (W, C, C), 0.004, 1.0, 9.0),  # estrato visto
    make_result("q6", SEEN, (W, W, W), 0.004, 1.0, 9.0),
    make_result("q7", TEMPORAL, (W, W, C), 0.003, 1.3, 5.0),
]


@pytest.fixture(scope="module")
def comparison():
    return build(RESULTS, CONDITIONS)


def test_the_knowledge_update_questions_are_a_stratum_of_their_own(comparison):
    assert comparison["seen_type"] == "knowledge-update"
    assert comparison["main"]["questions"] == 5  # q1, q2, q3, q4, q7
    assert comparison["seen"]["questions"] == 2  # q5 e q6
    assert set(comparison["main"]["by_type"]) == {TEMPORAL, MULTI}  # sem o KU
    assert set(comparison["seen"]["by_type"]) == {SEEN}
    assert comparison["concurrency"] == [2]


def test_correct_answers_by_condition_and_type_with_the_wilson_interval(comparison):
    conditions = comparison["main"]["conditions"]
    assert conditions[RAG]["correct"] == 4 and conditions[RAG]["answered"] == 5
    assert conditions[RAG]["wilson"] == pytest.approx((0.3755, 0.9638), abs=1e-4)
    assert conditions[AGENT_CHECKED]["correct"] == 2
    assert conditions[AGENT_CHECKED]["wilson"] == pytest.approx((0.1176, 0.7693), abs=1e-4)
    assert conditions[FLAT_DATED]["answered"] == 4  # q4 não rodou
    assert conditions[FLAT_DATED]["correct"] == 1
    assert conditions[FLAT_DATED]["wilson"] == pytest.approx((0.0456, 0.6994), abs=1e-4)
    by_type = comparison["main"]["by_type"]
    assert by_type[TEMPORAL][RAG] == {"answered": 4, "correct": 3}  # q1, q4, q7
    assert by_type[TEMPORAL][FLAT_DATED] == {"answered": 3, "correct": 0}
    assert by_type[MULTI][AGENT_CHECKED] == {"answered": 1, "correct": 0}
    seen = comparison["seen"]["conditions"]
    assert (seen[RAG]["correct"], seen[FLAT_DATED]["correct"]) == (1, 1)
    assert seen[RAG]["wilson"] == pytest.approx((0.0945, 0.9055), abs=1e-4)


def test_the_discordant_pairs_and_mcnemar_use_only_the_main_stratum(comparison):
    # rag × agent_checked (5): ambas q1; só o rag q3, q4, q7; só o agent_checked q2
    checked = comparison["main"]["pairs"]["rag_vs_agent_checked"]
    assert (checked["both"], checked["only_first"], checked["only_second"], checked["neither"]) == (
        1,
        3,
        1,
        0,
    )
    assert checked["mcnemar_p"] == pytest.approx(0.625)  # b = 3, c = 1
    # rag × flat_dated, só onde as duas responderam (q1, q2, q3, q7): só o rag q1, q7; ambas q3
    flat = comparison["main"]["pairs"]["rag_vs_flat_dated"]
    assert (flat["both"], flat["only_first"], flat["only_second"], flat["neither"]) == (1, 2, 0, 1)
    assert flat["mcnemar_p"] == pytest.approx(0.5)  # 2 × (1/4)
    seen = comparison["seen"]["pairs"]["rag_vs_agent_checked"]  # q5: só o rag; q6: nenhuma
    assert (seen["only_first"], seen["only_second"], seen["neither"]) == (1, 0, 1)


def test_cost_per_answer_per_correct_answer_and_the_totals_with_and_without_the_build(comparison):
    conditions = comparison["main"]["conditions"]
    rag = conditions[RAG]  # leitor 0,0003 + embeddings 0,001; 0,002; 0,006; 0; 0,003
    assert rag["cost_per_answer"]["mean"] == pytest.approx(0.0135 / 5)
    assert rag["cost_per_answer"]["median"] == pytest.approx(0.0023)
    assert rag["total"]["without_construction"] == pytest.approx(0.0135)
    assert rag["total"]["with_construction"] == pytest.approx(0.0135)  # o `rag` não tem construção
    assert rag["construction"] == {"per_question": 0.0, "total": 0.0}
    assert rag["cost_per_correct"]["without_construction"] == pytest.approx(0.0135 / 4)
    assert rag["embeddings"]["cost_usd"] == pytest.approx(0.012)
    assert rag["embeddings"]["api_cost_usd"] is None  # a API não informou o custo
    assert rag["tokens_read"] == 100
    checked = conditions[AGENT_CHECKED]  # 5 × 0,0009; construção 5 × 0,00063
    assert checked["total"]["without_construction"] == pytest.approx(0.0045)
    assert checked["construction"]["per_question"] == pytest.approx(6.3e-4)
    assert checked["total"]["with_construction"] == pytest.approx(0.0045 + 0.00315)
    assert checked["cost_per_correct"]["without_construction"] == pytest.approx(0.0045 / 2)
    assert checked["cost_per_correct"]["with_construction"] == pytest.approx(0.00765 / 2)
    assert checked["tokens_read"] == 300
    flat = conditions[FLAT_DATED]  # 4 respostas; a construção só das 4
    assert flat["total"]["without_construction"] == pytest.approx(0.0012)
    assert flat["total"]["with_construction"] == pytest.approx(0.0012 + 4 * 6.3e-4)
    assert flat["cost_per_correct"]["with_construction"] == pytest.approx(0.00372)
    assert comparison["main"]["judge_cost"] == pytest.approx(5 * 1.5e-5)


def test_an_abstention_question_answered_with_abstained_counts_as_correct():
    A = "abstained"
    results = [  # rótulos: (agent_checked, flat_dated, rag)
        make_result("a1_abs", TEMPORAL, (A, W, A), 0.001, 1.0, 1.0, abstention=True),
        make_result("a2_abs", TEMPORAL, (W, A, W), 0.001, 1.0, 1.0, abstention=True),  # errada
        make_result("r1", TEMPORAL, (A, C, A), 0.001, 1.0, 1.0),  # respondível: abstenção é erro
    ]
    main = build(results, CONDITIONS)["main"]
    conditions = main["conditions"]

    # rag: a1_abs certa, a2_abs "wrong", r1 "abstained" sem ser de abstenção
    assert conditions[RAG]["correct"] == 1
    assert conditions[RAG]["wilson"] == pytest.approx(wilson(1, 3))
    assert conditions[RAG]["cost_per_correct"]["without_construction"] == pytest.approx(
        conditions[RAG]["total"]["without_construction"]
    )
    assert conditions[AGENT_CHECKED]["correct"] == 1  # a1_abs; r1 "abstained" não conta
    assert conditions[FLAT_DATED]["correct"] == 2  # a2_abs "abstained" e r1 "correct"
    assert main["by_type"][TEMPORAL][RAG] == {"answered": 3, "correct": 1}
    # rag × flat_dated: só o rag a1_abs; só o flat a2_abs e r1; nenhuma das duas, nenhuma
    pair = main["pairs"]["rag_vs_flat_dated"]
    assert (pair["both"], pair["only_first"], pair["only_second"], pair["neither"]) == (0, 1, 2, 0)


def test_latency_has_median_and_p90_per_stage_and_leaves_the_cached_retrieval_out(comparison):
    latency = comparison["main"]["conditions"][RAG]["latency"]
    # recuperação de q1, q3, q4, q7 (q2 é do cache): 0,9; 1,1; 1,3; 1,5
    assert latency["retrieval"] == {"median": pytest.approx(1.2), "p90": 1.5, "n": 4, "excluded": 1}
    # leitor de q1, q2, q3, q4, q7: 1; 2; 3; 4; 5
    assert latency["reader"] == {"median": 3.0, "p90": 5.0, "n": 5, "excluded": 0}
    assert latency["judge"]["median"] == 0.25
    checked = comparison["main"]["conditions"][AGENT_CHECKED]["latency"]
    assert checked["retrieval"] is None  # a busca na memória está dentro do leitor
    assert checked["reader"]["median"] == 3.0


def test_a_stratum_without_questions_is_empty_and_the_text_says_so():
    empty = build([RESULTS[0]], CONDITIONS)["seen"]

    assert empty["questions"] == 0
    assert empty["conditions"][RAG]["wilson"] is None
    assert empty["conditions"][RAG]["cost_per_correct"]["without_construction"] is None
    assert empty["conditions"][RAG]["latency"] is None


def test_the_text_shows_both_strata_the_pairs_and_the_declared_concurrency(comparison):
    text = "\n".join(comparison_lines(comparison))

    assert "Concurrent embeddings requests: 2" in text
    assert "Main stratum (without knowledge-update): 5 questions" in text
    assert "Questions seen in earlier stages (knowledge-update): 2 questions" in text
    assert "rag           4/5  [0.38-0.96]" in text
    assert "Discordant pairs rag vs agent_checked: rag only 3, agent_checked only 1" in text
    assert "exact McNemar p = 0.6250" in text
    assert "retrieval 1.20 / 1.50 (1 left out: vectors read from the cache)" in text


def test_the_build_of_compacted_is_its_summaries_and_raw_truncated_and_rag_have_none():
    result = make_result("q1", TEMPORAL, (C, W, C), 0.001, 0.9, 2.0)
    result["compaction"]["cost_usd"] = 0.002
    result["conditions"][COMPACTED] = entry(C, 0.0003, 100, 2.0)

    stratum = build([result], (COMPACTED, RAG))["main"]["conditions"]

    assert stratum[COMPACTED]["construction"] == {"per_question": 0.002, "total": 0.002}
    assert stratum[COMPACTED]["total"]["with_construction"] == pytest.approx(0.0003 + 0.002)
    assert stratum[RAG]["construction"]["total"] == 0.0
