# Keep system-wide PYTHONPATH entries (e.g. ROS) out of the project venv.
unexport PYTHONPATH
# --no-sync: keep what `make setup` installed.
RUN := uv run --no-sync

.PHONY: setup hooks test lint format clean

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

clean:            ## remove run outputs, caches and the ragkit index
	rm -rf runs .evalkit_cache .evalkit-gate .ragkit
