"""evalkit scorers specific to this app's answer format."""

from __future__ import annotations

import json
import re

from evalkit.core.registry import SCORERS
from evalkit.core.schemas import Score
from evalkit.scorers.deterministic import BaseScorer, ScorerParams
from pydantic import Field

_TOKEN = re.compile(r"[a-z0-9]+")


class FaithfulnessParams(ScorerParams):
    min_support: float = Field(
        0.8, ge=0, le=1, description="Share of a sentence's tokens the passages must contain."
    )


@SCORERS.register("faithfulness", FaithfulnessParams)
class Faithfulness(BaseScorer):
    """Share of answer sentences whose tokens appear in the passages the answer cites.

    Reads `passages` ([{source, quote}]) from the app's JSON output. n/a for abstentions; 0 when
    an answer cites no passage, since nothing then supports it."""

    impl = "faithfulness"

    def _score(self, example, output):
        resp = self._response(output)
        if resp.abstained:
            return self._skip("abstained")
        try:
            passages = json.loads(output.output).get("passages") or []
        except (json.JSONDecodeError, AttributeError):
            passages = []
        cited = set(resp.citations)
        support = set(
            _TOKEN.findall(
                " ".join(p.get("quote", "") for p in passages if p.get("source") in cited).lower()
            )
        )
        sentences = [s for s in re.split(r"(?<=[.!?])\s+", resp.answer) if _TOKEN.search(s)]
        if not sentences:
            return self._result(False, "empty answer")
        ok = 0
        for s in sentences:
            toks = _TOKEN.findall(s.lower())
            ok += sum(t in support for t in toks) / len(toks) >= self.params.min_support
        detail = f"{ok}/{len(sentences)} sentences supported"
        return Score(metric=self.name, value=round(ok / len(sentences), 4), detail=detail)
