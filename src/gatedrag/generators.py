"""Project generator: an extractive answer from the best-matching sentences of the passages."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field
from ragkit.core.registry import GENERATORS
from ragkit.core.schemas import Claim, ClaimCitation, GeneratedAnswer, Generation, ScoredChunk
from ragkit.core.text import words
from ragkit.generation.generators import _prose_sentences

# Words that carry no meaning for overlap: without this list "what is the default" matches
# every sentence that contains "the".
_STOPWORDS = """a an and are as at be by can do does for from how i in is it its me my of on or
should that the their them then there these this to was what when where which who why will with you
your"""
STOPWORDS = frozenset(_STOPWORDS.split())


def content_words(text: str, ignore: frozenset[str] = frozenset()) -> set[str]:
    return {w for w in words(text) if w not in STOPWORDS and w not in ignore}


class MultiExtractiveParams(BaseModel):
    model_config = ConfigDict(extra="forbid")

    sentences: int = Field(2, ge=1, description="Most sentences in one answer.")
    per_passage: int = Field(1, ge=1, description="Most sentences taken from one passage.")
    min_overlap: float = Field(
        0.34,
        ge=0,
        le=1,
        description="Share of the question's content words the best sentence must hit.",
    )
    follow_up_overlap: float = Field(
        0.25, ge=0, le=1, description="Share a second or later sentence must hit to be added."
    )
    ignore_words: list[str] = Field(
        default_factory=list, description="Words on nearly every page, e.g. the product name."
    )


class MultiExtractiveGenerator:
    """Answers with the sentences that best overlap the question, best first.

    Abstains (status insufficient_context) when even the best sentence covers too little of the
    question. Two sentences let one answer combine facts from two pages (multi-hop questions)."""

    def __init__(self, params: MultiExtractiveParams):
        self.p = params
        self.ignore = frozenset(w.lower() for w in params.ignore_words)

    def generate(self, query: str, context: list[ScoredChunk]) -> Generation:
        q = content_words(query, self.ignore)
        ranked: list[tuple[float, int, str]] = []
        for label, sc in enumerate(context, start=1):
            scored = sorted(
                (
                    (len(q & content_words(s, self.ignore)) / (len(q) or 1), s)
                    for s in _prose_sentences(sc.chunk.text)
                ),
                key=lambda x: -x[0],
            )
            ranked += [(o, label, s) for o, s in scored[: self.p.per_passage] if o > 0]
        ranked.sort(key=lambda r: (-r[0], r[1]))
        if not ranked or ranked[0][0] < self.p.min_overlap:
            return Generation(
                answer=GeneratedAnswer(
                    status="insufficient_context", missing_information="low overlap"
                )
            )
        picked = [ranked[0]] + [r for r in ranked[1:] if r[0] >= self.p.follow_up_overlap]
        claims = [
            Claim(text=s, citations=[ClaimCitation(source_id=f"S{label}", quote=s)])
            for _, label, s in picked[: self.p.sentences]
        ]
        return Generation(answer=GeneratedAnswer(status="answered", claims=claims))


@GENERATORS.register("multi_extractive", MultiExtractiveParams)
def _multi_extractive(params: MultiExtractiveParams, **_) -> MultiExtractiveGenerator:
    return MultiExtractiveGenerator(params)
