"""The workflows' safety properties, checked as data: CI cannot be read from this machine."""

from pathlib import Path

import yaml

GATE = yaml.safe_load(Path(".github/workflows/eval-gate.yml").read_text())
CI = yaml.safe_load(Path(".github/workflows/ci.yml").read_text())
SAME_REPO = "github.event.pull_request.head.repo.full_name == github.repository"


def uses(step: dict) -> str:
    return step.get("uses", "")


def test_gate_runs_on_pull_requests_only():
    assert set(GATE[True]) == {"pull_request"}  # PyYAML reads the `on` key as True


def test_jobs_that_read_secrets_skip_fork_prs():
    assert GATE["jobs"]["gate"]["if"] == SAME_REPO
    assert SAME_REPO in CI["jobs"]["test"]["if"]
    fork = GATE["jobs"]["fork"]
    assert fork["if"] == SAME_REPO.replace("==", "!=")
    assert "secrets." not in yaml.safe_dump(fork)


def test_deploy_key_is_loaded_right_after_checkout():
    for steps in (GATE["jobs"]["gate"]["steps"], CI["jobs"]["test"]["steps"]):
        assert uses(steps[0]).startswith("actions/checkout@")
        assert uses(steps[1]) == "webfactory/ssh-agent@v0.9.0"
        assert steps[1]["with"]["ssh-private-key"] == "${{ secrets.EVALKIT_DEPLOY_KEY }}"


def test_only_the_gate_job_can_write_pull_requests():
    assert GATE["permissions"] == {"contents": "read"}
    assert GATE["jobs"]["gate"]["permissions"]["pull-requests"] == "write"
    assert "pull-requests" not in GATE["jobs"]["fork"]["permissions"]
    assert CI["permissions"] == {"contents": "read"}


def test_gate_uses_the_evalkit_action_at_the_pinned_tag():
    steps = GATE["jobs"]["gate"]["steps"]
    checkout = next(s for s in steps if s.get("with", {}).get("repository") == "MAJIIDMN/evalkit")
    assert checkout["with"]["ref"] == "${{ steps.pin.outputs.tag }}"
    action = next(s for s in steps if uses(s) == "./.evalkit-action")
    assert action["with"] == {"config": "configs/rag.yaml", "gate-config": "configs/gate.yaml"}
