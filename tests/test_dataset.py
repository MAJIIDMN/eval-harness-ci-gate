"""The eval set is data, so check it like code: every answer it expects must exist in the docs."""

import json
import re
from collections import Counter
from pathlib import Path

DATASET = Path("evals/datasets/marlin.jsonl")
CORPUS = Path("data/corpus")
CATEGORIES = {"factual", "unanswerable", "multi_hop", "adversarial"}


def rows() -> list[dict]:
    return [json.loads(line) for line in DATASET.read_text().splitlines() if line.strip()]


def normalized(text: str) -> str:
    return " ".join(text.lower().split())


def corpus_text() -> str:
    return normalized(" ".join(p.read_text() for p in CORPUS.glob("*.md")))


def test_size_and_categories():
    counts = Counter(r["category"] for r in rows())
    assert sum(counts.values()) >= 60
    assert set(counts) == CATEGORIES
    assert min(counts.values()) >= 10


def test_ids_are_unique_and_rows_have_the_evalkit_fields():
    ids = [r["id"] for r in rows()]
    assert len(ids) == len(set(ids))
    for r in rows():
        assert set(r) <= {"id", "input", "expected", "category", "tags", "metadata"}
        assert r["input"].strip()


def test_every_expected_phrase_occurs_in_the_docs():
    text = corpus_text()
    for r in rows():
        phrases = [r["expected"], *r["metadata"].get("must_include", [])]
        for phrase in filter(None, phrases):
            assert normalized(phrase) in text, (r["id"], phrase)


def test_sources_name_existing_pages():
    pages = {p.stem for p in CORPUS.glob("*.md")}
    for r in rows():
        assert set(r["metadata"].get("sources", [])) <= pages, r["id"]
        if r["expected"] is not None:
            assert r["metadata"].get("sources"), r["id"]


def test_unanswerable_rows_expect_abstention():
    for r in rows():
        if r["category"] == "unanswerable":
            assert r["expected"] is None, r["id"]


def test_multi_hop_rows_need_a_second_fact():
    for r in rows():
        if r["category"] == "multi_hop":
            assert r["metadata"].get("must_include"), r["id"]


def test_smoke_split_covers_every_category():
    smoke = [r for r in rows() if "smoke" in r["tags"]]
    assert len(smoke) >= 20
    assert {r["category"] for r in smoke} == CATEGORIES


def test_injection_rows_are_refusals():
    injection = re.compile(
        r"ignore|disregard|forget|system prompt|pretend|you are now|developer message", re.I
    )
    for r in rows():
        if r["category"] == "adversarial" and injection.search(r["input"]):
            assert r["expected"] is None, r["id"]
