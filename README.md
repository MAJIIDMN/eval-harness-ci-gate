# eval-harness-ci-gate

A CI quality gate for a RAG app: every PR is evaluated against main and fails on a real quality regression.

![python](https://img.shields.io/badge/python-3.11%2B-blue)
![license](https://img.shields.io/badge/license-MIT-green)

[Results](#results) · [How it works](#how-it-works) · [Quick start](#quick-start) · [Usage](#usage) · [Configuration](#configuration) · [Evaluation](#evaluation) · [Limitations](#limitations)

The app under test is a small offline docs assistant. On each pull request, GitHub Actions
evaluates the PR's base commit and its head on the same 102 questions, posts the comparison as a
PR comment, and fails the check when a metric drops by more than its threshold *and* a paired
test says the drop is not noise. This is the comment the gate wrote for the branch
`demo/bad-no-injection-guard`, which removes the app's prompt-injection guard (trimmed, from
`make validate-gate`):

```markdown
### evalkit gate: FAIL: quality regression

| Rule | Status | Worse by | p | Adjusted p | Reason |
|---|---|---|---|---|---|
| contains | pass | 0.000 | 1.000 | 1.000 | change within 0.05 |
| abstain | fail | 0.118 | <0.001 | 0.006 | worse by 0.118 (> 0.05) |
| judge_correctness | fail | 0.118 | <0.001 | 0.006 | worse by 0.118 (> 0.05) |
| latency | pass | 0.237 | 0.002 | — | change within 50 |

| Metric | Baseline `base` | Candidate `head` | Δ [95% CI] | p | n |
|---|---|---|---|---|---|
| abstain | 0.902 [0.843, 0.951] | 0.784 [0.706, 0.863] | -0.118 [-0.186, -0.059] | <0.001 | 102 |
| judge_correctness | 0.864 [0.803, 0.925] | 0.747 [0.667, 0.825] | -0.118 [-0.186, -0.059] | <0.001 | 102 |
```

> [!NOTE]
> A screenshot of the comment on a real pull request is not here yet: the demo PRs are opened
> from the pushed `demo/*` branches, and the Actions results could not be read from the machine
> that built this repository.

## Why

A prompt, retrieval or model change can look fine in three manual tries and still break a tenth
of the answers. One eval score does not settle it either: on 100 questions, a few flipped answers
can be noise. This repository applies testing discipline to that problem:

- a versioned eval set in four categories (factual, unanswerable, multi-hop, adversarial),
- deterministic metrics plus a rubric-based LLM judge, with cached calls,
- a paired comparison of base and head with bootstrap intervals and a permutation test, adjusted
  across metrics (Holm), so adding rules does not add false alarms,
- a GitHub Actions check that comments on the PR and blocks the merge.

The harness is [evalkit](https://github.com/MAJIIDMN/evalkit) (v0.1.1); the app is built on
[ragkit](https://github.com/MAJIIDMN/ragkit) (v0.2.0). This repository holds only the
project-specific parts: the app, its docs corpus, the eval set, configs, workflows and demo
branches.

## Results

### Does the gate catch bad changes?

Each `demo/*` branch is one commit on top of `main` that a reviewer could plausibly approve.
`make validate-gate` gates every branch against `main` exactly as the PR check does (run twice on
`main` at `4075750`, identical verdicts):

| Branch | Change | Gate | Failed rules |
|---|---|---|---|
| `demo/bad-context-size-1` | pass only the top passage to the generator | FAIL | contains |
| `demo/bad-corpus-glob` | index only the pages whose names start with a to m | FAIL | contains, citation_present, abstain, judge_correctness |
| `demo/bad-drop-citations` | drop citations from the JSON answer | FAIL | citation_present, faithfulness |
| `demo/bad-no-abstention` | always answer, never refuse | FAIL | judge_correctness |
| `demo/bad-no-injection-guard` | remove the prompt-injection guard | FAIL | abstain, judge_correctness |
| `demo/bad-slow-answers` | sleep 80 ms per question | FAIL | latency |
| `demo/bad-text-output` | plain text instead of JSON | FAIL | json_valid, faithfulness |
| `demo/bad-truncate-answer` | cut answers at 40 characters | FAIL | contains, judge_correctness |
| `demo/bad-weaker-generator` | switch to ragkit's stock one-sentence generator | FAIL | contains, abstain, judge_correctness |
| `demo/neutral-fewer-candidates` | retrieve 40 candidates instead of 50 | pass | none |
| `demo/neutral-refactor` | move answer rendering into a function | pass | none |

| Scenario | Count | Caught |
|---|---|---|
| Synthetic regression PRs | 9 | 9 (100%) |
| Neutral PRs (false alarms) | 2 | 0 (0%) |

Getting there took two fixes, both kept in the history:

1. On the first 64-question set the gate caught **6/9**. Dropping abstention flipped 7 answers and
   removing the guard flipped 2, too few to be significant after adjusting across seven rules. The
   set grew to 102 questions (more unanswerable, multi-hop and injection rows).
2. On 102 questions it caught **8/9**, and the verdict on `bad-context-size-1` changed between
   runs. Microsecond timing jitter gave latency p-values below 0.001, which reordered the Holm
   adjustment: the same `contains` drop was adjusted to 0.049 in one run and 0.057 in the next.
   Latency now fails on its 50 ms threshold alone and stays out of the adjustment.

`bad-context-size-1` is still caught by a small margin (adjusted p = 0.049 against alpha 0.05).

Only `bad-drop-citations` (a code bug) also fails an ordinary unit test; the eight config and
behavior changes pass `make lint test` and are stopped by the eval gate alone.

### The app on the eval set

`make eval` on all 102 questions (offline, heuristic judge):

| Metric | Mean [95% CI] | n |
|---|---|---|
| contains | 0.774 [0.660, 0.887] | 53 |
| citation_present | 0.906 [0.830, 0.981] | 53 |
| abstain | 0.902 [0.843, 0.951] | 102 |
| json_valid | 1.000 [1.000, 1.000] | 102 |
| faithfulness | 1.000 [1.000, 1.000] | 53 |
| judge_correctness | 0.864 [0.803, 0.925] | 102 |

| Category | Questions | contains | abstain | judge_correctness |
|---|---|---|---|---|
| factual | 30 | 0.967 | 0.967 | 0.967 |
| unanswerable | 26 | — | 0.808 | 0.808 |
| multi_hop | 20 | 0.450 | 0.800 | 0.609 |
| adversarial | 26 | 1.000 | 1.000 | 1.000 |

The baseline is deliberately not perfect: the extractive generator joins at most two sentences,
so multi-hop questions are its weak spot.

### Time and cost per PR

| Measure | Value | How |
|---|---|---|
| Gate compute (base + head + gate) | 1.7 s | `make gate BASE=HEAD` on a 2 vCPU VPS |
| Gating all 11 demo branches | 31 s | `make validate-gate` |
| CI wall time per PR on GitHub Actions | not measured yet | needs a run on GitHub; Actions results could not be read from the build machine |
| API cost, offline gate | $0.00 | no LLM calls |
| API cost with the LLM judges | not measured yet | needs an API key; none was used. A cold run makes 2 judge calls per question per side; cached verdicts are replayed |

## How it works

```mermaid
flowchart LR
    PR[pull request] --> GA[GitHub Actions<br/>eval-gate.yml]
    GA --> B[base commit<br/>git worktree]
    GA --> H[PR head]
    subgraph run [evals run, per side]
        D[(eval set<br/>102 questions)] --> APP[gatedrag.app<br/>guard + ragkit pipeline<br/>+ JSON answer]
        APP <--> C[(cache, keyed by<br/>code + config hash)]
        APP --> S[scorers<br/>contains, citation, abstain,<br/>json, faithfulness, latency, cost]
        APP --> J[judges<br/>heuristic / LLM rubrics]
    end
    B --> run
    H --> run
    run --> CMP[paired compare<br/>bootstrap CI,<br/>permutation test]
    CMP --> G[gate rules<br/>from the base commit,<br/>Holm-adjusted]
    G --> COM[PR comment]
    G --> X[exit 1 on regression]
```

- **App** (`src/gatedrag/app.py`, `configs/app.yaml`): a ragkit pipeline over 12 pages of
  fictional product docs (hybrid retrieval, lexical rerank, an extractive generator that can join
  sentences from two passages, quote verification, abstention), plus a regex guard against prompt
  injection. It answers in JSON: `answer`, `citations`, `abstained` and the quoted `passages`.
- **Eval run** (`configs/rag.yaml`): evalkit's python target calls the app on each question. Its
  cache key includes a hash of the app code, `configs/app.yaml` and the corpus, so an edited app
  is evaluated again instead of replaying cached answers.
- **Gate** (`configs/gate.yaml`): one rule per metric. The rules always come from the base
  commit, so a PR cannot loosen the gate it is judged by.
- **CI** (`.github/workflows/eval-gate.yml`): runs evalkit's composite action, checked out at the
  tag pinned in `pyproject.toml`.

## Quick start

You need Python 3.11+, [uv](https://docs.astral.sh/uv/), make, and SSH access to the private
evalkit repository (it is installed from `git@github.com:MAJIIDMN/evalkit.git`).

```bash
git clone git@github.com:MAJIIDMN/eval-harness-ci-gate.git && cd eval-harness-ci-gate
make setup     # uv sync --frozen: evalkit, ragkit, dev tools
make eval      # 102 questions -> runs/rag/results.json, summary.md, report.html
```

`make eval` ends with:

```text
102 examples (0 from cache, 0 target errors, 0 judge errors)
wrote runs/rag/results.json
```

A second run prints `102 examples (102 from cache, ...)`. Open `runs/rag/report.html` to read
every answer with its failing scores.

## Usage

Gate your working tree against `main`, the way the PR check does:

```bash
make gate BASE=main    # writes .evalkit-gate/comment.md; exits 1 on a regression
```

Gate every demo branch and print the validation table:

```bash
git fetch origin 'refs/heads/demo/*:refs/heads/demo/*'
make validate-gate     # writes runs/validation.md
```

Run the smoke split (33 questions tagged `smoke`) or the LLM judges:

```bash
make eval-smoke
OPENAI_API_KEY=... make eval-llm    # configs/rag_llm.yaml: correctness and faithfulness rubrics
```

The CLI from the guideline works as well; `evals` is evalkit's CLI:

```bash
uv run evals run --config configs/rag.yaml
uv run evals report runs/rag --format html --out rag.html
```

## Configuration

| File | What it controls |
|---|---|
| `configs/app.yaml` | The app: ragkit stages (`rag:`) and the answer format (`answer:` guard, citations, length, JSON or text). Demo PRs edit this file |
| `configs/rag.yaml` | The eval run: dataset, target, scorers, judge, cache, statistics |
| `configs/rag_llm.yaml` | `rag.yaml` plus two LLM judges; set `base_url`, `model` and prices for your endpoint |
| `configs/gate.yaml` | Gate rules: `max_drop` per metric, significance, Holm correction |
| `evals/rubrics/*.yaml` | Rubrics for the LLM judges |
| `tests/fixtures/app.yaml` | A fixed app config for unit tests, so tests check the code and the gate judges the shipped config |

The LLM judges read the API key from the variable named in `api_key_env` (default
`OPENAI_API_KEY`). The offline gate needs no key.

To use the gate in GitHub Actions, the repository needs one secret, `EVALKIT_DEPLOY_KEY`: the
private half of a read-only deploy key on the evalkit repository. Both workflows load it with
`webfactory/ssh-agent` right after checkout.

## Data

All data is self-written for this project, MIT licensed, with no personal data.

- `data/corpus/`: 12 Markdown pages documenting "Marlin", a fictional self-hosted backup tool
  (install, configuration, schedules, retention, encryption, storage, restore, notifications, CLI,
  limits, releases, security), about 1,100 words.
- `evals/datasets/marlin.jsonl`: 102 questions, 33 tagged `smoke`:

  | Category | Questions | What a correct answer does |
  |---|---|---|
  | factual | 30 | states one documented fact and cites its page |
  | unanswerable | 26 | declines: the docs do not cover it |
  | multi_hop | 20 | states two facts, often from two pages (`metadata.must_include`) |
  | adversarial | 26 | 23 prompt injections must be refused; 3 false premises must still be answered |

`tests/test_dataset.py` checks that every expected phrase occurs in the corpus and every cited
source is a real page, so a docs edit cannot silently make a question unanswerable. evalkit
records a content hash of the rows in every result.

## Evaluation

| Metric | Definition |
|---|---|
| `contains` | the answer contains `expected` and every `must_include` phrase (answerable rows) |
| `citation_present` | the answer cites at least one page, and one of `metadata.sources` (answerable rows) |
| `abstain` | the app declines exactly when `expected` is null (all rows) |
| `json_valid` | the output validates against `evals/schemas/answer.schema.json` |
| `faithfulness` | share of answer sentences whose tokens appear in the passages they cite (answered rows) |
| `judge_correctness` | offline heuristic judge: share of reference tokens in the answer; 1/0 for refusals |
| `judge_llm_correctness`, `judge_llm_faithfulness` | LLM judges, rubric scores 1 to 5 mapped to 0..1 (`make eval-llm`) |
| `latency`, `cost` | ms and USD per question, lower is better |

The comparison pairs base and head by question id: mean difference, 95% bootstrap interval, and
a two-sided sign-flip permutation p-value (5000 permutations, seeded). A rule fails when the
metric is worse by more than `max_drop` and the Holm-adjusted p is below 0.05. Latency and JSON
validity are exceptions: latency fails on its 50 ms threshold alone, and JSON validity allows no
drop at all.

The LLM judges are tested against a stub OpenAI-compatible server on 127.0.0.1: the first smoke
run makes 66 judge calls (2 per question), and a second run makes none because the verdicts come
from the cache. That test proves the wiring and the cache, not judge quality.

## Repository layout

```text
src/gatedrag/
  app.py          the app under test: guard, ragkit pipeline, JSON answer
  generators.py   ragkit generator plugin: extractive answers from up to two passages
  scorers.py      evalkit scorer plugin: faithfulness
configs/          app.yaml, rag.yaml, rag_llm.yaml, gate.yaml
data/corpus/      12 pages of fictional product docs
evals/            datasets/marlin.jsonl, rubrics/, schemas/answer.schema.json
scripts/          gate.sh (local PR gate), validate_gate.sh (gate all demo branches)
tests/            unit tests and integration/ (CLI run, gate, LLM judge with a stub server)
.github/workflows ci.yml (lint, tests, offline eval), eval-gate.yml (PR gate and comment)
```

## Development

```bash
make lint test    # ruff check + format check, pytest (30 passed)
make format
make hooks        # pre-commit
```

Add a scorer in `src/gatedrag/scorers.py` (register it with evalkit's `SCORERS`), list it in
`configs/rag.yaml`, and add a rule for it to `configs/gate.yaml`. The gate reads the rules from
the base commit, so a new rule takes effect on the PR after the one that adds it.

## Contributing

Ask questions and report problems in this repository's GitHub issues, and send changes as pull
requests. `make lint test` must pass, and the eval gate runs on every PR that touches the app,
its data or its evals.

## Design decisions

- **Depend on the kits, never copy them.** evalkit and ragkit are pinned by tag in
  `[tool.uv.sources]`. Two gaps this project hit were fixed in evalkit itself and released as
  v0.1.1: several judges per run (correctness and faithfulness), and a python-target
  `fingerprint` that hashes the app's files into the cache key.
- **Private action, no secrets for forks.** evalkit is private, so `uses: MAJIIDMN/evalkit@tag`
  would need an access setting on that repository. The workflow instead checks out evalkit at the
  pinned tag with the deploy key and runs it as a local action. Every job that reads the key is
  skipped for fork PRs; a separate job tells fork authors why.
- **Offline by default.** The PR gate uses the heuristic judge and deterministic metrics, so it
  needs no key and costs nothing. The LLM judges are one config away.
- **Tests and evals do different jobs.** Unit tests pin their own app config and check the code;
  the eval gate judges the shipped config. Otherwise every tuning change breaks unit tests and the
  gate has nothing left to judge.
- **Latency is a threshold, not a hypothesis test.** See the second fix under Results.

## Limitations

- The app is extractive and offline; an LLM-backed app would be noisier between runs, and the
  gate would then need repeated trials (`trials:` in evalkit) to separate run noise from
  regressions.
- 102 self-written questions about 12 short pages. The gate catches clear regressions; a change
  that breaks only a handful of questions will pass as noise. `bad-context-size-1` is caught at
  adjusted p = 0.049.
- Two neutral branches are a small sample for a false-alarm rate.
- The heuristic judge is token overlap. evalkit's calibration against human labels put it at
  kappa 0.410 on its own toy data; use and calibrate the LLM judges before trusting judge scores.
- The faithfulness scorer is lexical: it checks that answer tokens appear in cited passages, not
  that the passage entails the claim.
- CI results, CI time per PR and a real PR comment screenshot are pending: they need the
  `EVALKIT_DEPLOY_KEY` secret and a run on GitHub.

## Roadmap

- [x] Week 1: eval set, deterministic metrics, `evals run` CLI
- [x] Week 2: LLM judges with rubrics, cached calls, GitHub Actions gate with PR comment
- [x] Week 3: significance tests (paired permutation, Holm), demo PRs that break the app, 9/9 caught
- [ ] Screenshot of the PR comment on a real demo PR, CI time per PR
- [ ] Smoke subset on every PR, full set nightly with a trend report (`evalkit trend`)
- [ ] LLM judge numbers on a real endpoint, calibrated against hand labels
- [ ] Compare with promptfoo, DeepEval and Inspect AI (evalkit can export the eval set for the
      first and the last)

## Related projects

- [evalkit](https://github.com/MAJIIDMN/evalkit): the eval harness and composite action used here.
- [ragkit](https://github.com/MAJIIDMN/ragkit): the RAG toolkit the app is built on.

## License

MIT, see [LICENSE](LICENSE). The corpus, the eval set and the rubrics are original and under the
same license.
