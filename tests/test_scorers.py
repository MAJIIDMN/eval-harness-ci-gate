import json

from evalkit.core.registry import SCORERS, StageSpec
from evalkit.core.schemas import Example, TargetOutput

import gatedrag.scorers  # noqa: F401  (registers the scorer)

EXAMPLE = Example(id="x", input="What is the default log level?", expected="info")


def faithfulness(answer, citations, passages, abstained=False, **params):
    scorer = SCORERS.create(StageSpec(impl="faithfulness", **params))
    out = {"answer": answer, "citations": citations, "abstained": abstained, "passages": passages}
    return scorer.score(EXAMPLE, TargetOutput(output=json.dumps(out)))


QUOTE = [{"source": "configuration", "quote": "The default log level is `info`."}]


def test_answer_copied_from_a_cited_passage_is_faithful():
    assert faithfulness("The default log level is info.", ["configuration"], QUOTE).value == 1.0


def test_sentence_not_in_any_cited_passage_lowers_the_score():
    score = faithfulness(
        "The default log level is info. Debug logs are kept for a year.", ["configuration"], QUOTE
    )
    assert score.value == 0.5
    assert score.detail == "1/2 sentences supported"


def test_passages_count_only_when_cited():
    assert faithfulness("The default log level is info.", [], QUOTE).value == 0.0


def test_abstention_is_not_scored():
    assert faithfulness("I don't know.", [], [], abstained=True).value is None


def test_plain_text_output_has_no_support():
    scorer = SCORERS.create(StageSpec(impl="faithfulness"))
    assert scorer.score(EXAMPLE, TargetOutput(output="info [configuration]")).value == 0.0


def test_target_error_scores_zero():
    scorer = SCORERS.create(StageSpec(impl="faithfulness"))
    assert scorer.score(EXAMPLE, TargetOutput(error="boom")).value == 0.0
