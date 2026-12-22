"""configs/gate.yaml on real runs: identical apps pass, a degraded app fails (exit 1)."""

import subprocess
import sys
from pathlib import Path

from tests.conftest import APP

BIN = Path(sys.executable).parent


def run(out: Path, name: str, app: str = APP) -> None:
    subprocess.run(
        [
            str(BIN / "evals"),
            "run",
            "--config",
            "configs/rag.yaml",
            "--output-dir",
            str(out),
            "-o",
            f"name={name}",
            "-o",
            "cache.impl=none",
            "-o",
            f"target.kwargs.config={app}",
        ],
        check=True,
        capture_output=True,
    )


def gate(out: Path, cand: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [
            str(BIN / "evals"),
            "gate",
            str(out / "base"),
            str(out / cand),
            "-c",
            "configs/gate.yaml",
            "--out",
            str(out / f"{cand}.md"),
        ],
        capture_output=True,
        text=True,
        check=False,
    )


def test_same_app_passes_and_an_app_without_abstention_fails(tmp_path, app_config):
    run(tmp_path, "base")
    run(tmp_path, "same")
    no_refusals = app_config(
        answer={"guard": False},
        rag={
            "abstention": {"enabled": False, "message": "n/a"},
            "generator": {
                "impl": "multi_extractive",
                "sentences": 2,
                "per_passage": 2,
                "min_overlap": 0.0,
                "ignore_words": ["marlin"],
            },
        },
    )
    run(tmp_path, "answers_everything", no_refusals)

    assert gate(tmp_path, "same").returncode == 0
    failed = gate(tmp_path, "answers_everything")
    assert failed.returncode == 1
    comment = (tmp_path / "answers_everything.md").read_text()
    assert "FAIL" in comment
    assert "| abstain | fail |" in comment
