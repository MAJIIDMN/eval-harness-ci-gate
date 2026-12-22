# Keep system-wide PYTHONPATH entries (e.g. ROS) out of the project venv.
unexport PYTHONPATH
# --no-sync: keep what `make setup` installed.
RUN := uv run --no-sync
BASE ?= main

.PHONY: setup hooks test lint format eval eval-smoke eval-llm gate validate-gate clean

setup:            ## project + evalkit[llm] + ragkit + dev tools
	uv sync --frozen

hooks:
	$(RUN) pre-commit install

test:
	$(RUN) pytest

lint:
	$(RUN) ruff check src tests
	$(RUN) ruff format --check src tests

format:
	$(RUN) ruff check --fix src tests
	$(RUN) ruff format src tests

eval:             ## full eval set -> runs/rag/results.json, summary.md, report.html
	$(RUN) evals run --config configs/rag.yaml

eval-smoke:       ## smoke split only (26 rows) -> runs/rag_smoke/
	$(RUN) evals run --config configs/rag.yaml -o dataset.split=smoke -o name=rag_smoke

eval-llm:         ## rag.yaml + LLM correctness/faithfulness judges; needs OPENAI_API_KEY
	$(RUN) evals run --config configs/rag_llm.yaml

gate:             ## gate this checkout against BASE (default main), like the PR check
	./scripts/gate.sh $(BASE)

validate-gate:    ## gate every demo/* branch against BASE -> runs/validation.md
	./scripts/validate_gate.sh $(BASE)

clean:            ## remove run outputs, caches and the ragkit index
	rm -rf runs .evalkit_cache .evalkit-gate .ragkit
