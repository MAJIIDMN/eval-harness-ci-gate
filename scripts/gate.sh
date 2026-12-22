#!/usr/bin/env bash
# Run the PR gate locally: evaluate BASE (default main) and the current checkout with
# configs/rag.yaml, gate them with the base commit's configs/gate.yaml, write the PR comment.
#   scripts/gate.sh [BASE]        -> .evalkit-gate/comment.md, exit 1 on a regression
# It runs the same script as CI: evalkit's action_gate.sh, from a checkout of evalkit at the tag
# pinned in pyproject.toml (cached in .evalkit-action/).
set -euo pipefail

cd "$(git rev-parse --show-toplevel)"
tag=$(sed -n 's/^evalkit = {.*tag = "\(v[0-9.]*\)".*/\1/p' pyproject.toml)
: "${tag:?no evalkit tag in pyproject.toml}"
action="${EVALKIT_ACTION:-.evalkit-action}"
if [ "$(git -C "$action" describe --tags --exact-match 2>/dev/null)" != "$tag" ]; then
  rm -rf "$action"
  git clone --quiet --depth 1 --branch "$tag" git@github.com:MAJIIDMN/evalkit.git "$action" || {
    echo "cannot clone evalkit $tag: the gate needs SSH read access to MAJIIDMN/evalkit" >&2
    exit 2
  }
fi

BASE_REF=$(git rev-parse "${1:-main}") \
EVAL_CONFIG="${EVAL_CONFIG:-configs/rag.yaml}" \
GATE_CONFIG="${GATE_CONFIG:-configs/gate.yaml}" \
EVALKIT="${EVALKIT:-$PWD/.venv/bin/evalkit}" \
  "$action/scripts/action_gate.sh"
