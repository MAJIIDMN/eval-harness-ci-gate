"""`evals run` end to end on the smoke split, through the public CLI."""

import json
import subprocess
import sys
from pathlib import Path

from tests.conftest import APP, smoke_rows

METRICS = {
    "contains",
    "citation_present",
    "abstain",
    "json_valid",
    "faithfulness",
    "latency",
    "cost",
    "judge_correctness",
}


def evals(*args: str) -> subprocess.CompletedProcess:
    cli = Path(sys.executable).with_name("evals")
    return subprocess.run([str(cli), *args], capture_output=True, text=True, check=False)


def test_run_writes_results_and_summary(tmp_path):
    proc = evals(
        "run",
        "--config",
        "configs/rag.yaml",
        "--output-dir",
        str(tmp_path),
        "-o",
        "dataset.split=smoke",
        "-o",
        "cache.impl=none",
        "-o",
        f"target.kwargs.config={APP}",
    )
    assert proc.returncode == 0, proc.stderr
    run = json.loads((tmp_path / "rag" / "results.json").read_text())
    assert set(run["metrics"]) == METRICS
    assert run["dataset_split"] == "smoke"
    assert len(run["examples"]) == smoke_rows()
    assert (tmp_path / "rag" / "summary.md").read_text().startswith("## evalkit run: rag")
    # The baseline app is good but not perfect; these floors catch a broken setup, not tuning.
    assert run["metrics"]["abstain"]["mean"] >= 0.9
    assert run["metrics"]["json_valid"]["mean"] == 1.0


def test_editing_the_app_config_reruns_the_app_instead_of_replaying_the_cache(tmp_path):
    import shutil

    for d in ("configs", "src", "data", "evals"):
        shutil.copytree(d, tmp_path / d)
    args = ("run", "--config", "configs/rag.yaml", "-o", "dataset.split=smoke")

    def cached() -> int:
        proc = subprocess.run(
            [str(Path(sys.executable).with_name("evals")), *args],
            capture_output=True,
            text=True,
            check=True,
            cwd=tmp_path,
            env={"PATH": "/usr/bin:/bin", "PYTHONPATH": str(tmp_path / "src")},
        )
        return int(proc.stdout.split(" examples (")[1].split(" from cache")[0])

    assert cached() == 0
    assert cached() == smoke_rows()
    app = tmp_path / "configs/app.yaml"
    app.write_text(app.read_text() + "# any byte change counts\n")
    assert cached() == 0
