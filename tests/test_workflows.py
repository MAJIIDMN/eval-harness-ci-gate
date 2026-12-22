"""The workflows' safety properties, checked as data: CI cannot be read from this machine."""

from pathlib import Path

import yaml

GATE = yaml.safe_load(Path(".github/workflows/eval-gate.yml").read_text())
CI = yaml.safe_load(Path(".github/workflows/ci.yml").read_text())


def uses(step: dict) -> str:
    return step.get("uses", "")


def test_gate_runs_on_pull_requests_only():
    assert set(GATE[True]) == {"pull_request"}  # PyYAML reads the `on` key as True


def test_workflows_read_no_secrets():
    # Fork PRs run both workflows, and GitHub gives them no secrets.
    for workflow in (GATE, CI):
        assert "secrets." not in yaml.safe_dump(workflow)


def test_only_the_gate_job_can_write_pull_requests():
    assert GATE["permissions"] == {"contents": "read"}
    assert GATE["jobs"]["gate"]["permissions"]["pull-requests"] == "write"
    assert CI["permissions"] == {"contents": "read"}
    assert "permissions" not in CI["jobs"]["test"]


def test_gate_uses_the_evalkit_action_at_the_pinned_tag():
    steps = GATE["jobs"]["gate"]["steps"]
    checkout = next(s for s in steps if s.get("with", {}).get("repository") == "MAJIIDMN/evalkit")
    assert checkout["with"]["ref"] == "${{ steps.pin.outputs.tag }}"
    action = next(s for s in steps if uses(s) == "./.evalkit-action")
    assert action["with"] == {"config": "configs/rag.yaml", "gate-config": "configs/gate.yaml"}
