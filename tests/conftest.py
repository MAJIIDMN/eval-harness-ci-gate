import os
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(autouse=True)
def _repo_root(monkeypatch):
    """Configs use paths relative to the repository root, as `make` and CI run them."""
    monkeypatch.chdir(ROOT)
    yield


APP = "tests/fixtures/app.yaml"


@pytest.fixture
def app_config(tmp_path):
    """Write a variant of the test app config with some `answer` or `rag` keys changed."""
    import yaml

    def make(answer=None, rag=None) -> str:
        cfg = yaml.safe_load((ROOT / APP).read_text())
        cfg["answer"].update(answer or {})
        cfg["rag"].update(rag or {})
        path = tmp_path / f"app_{len(os.listdir(tmp_path))}.yaml"
        path.write_text(yaml.safe_dump(cfg))
        return str(path)

    return make


def smoke_rows() -> int:
    """Rows tagged smoke in the eval set; the integration tests run that split."""
    import json

    lines = (ROOT / "evals/datasets/marlin.jsonl").read_text().splitlines()
    return sum("smoke" in json.loads(line)["tags"] for line in lines if line.strip())
