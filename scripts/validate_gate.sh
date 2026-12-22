#!/usr/bin/env bash
# Evaluate the evaluator: gate every demo/bad-* and demo/neutral-* branch against BASE (default
# main), the way the PR check would, and tabulate which ones the gate failed.
#   scripts/validate_gate.sh [BASE]   -> runs/validation.md; exit 1 if a bad branch passed or a
#                                        neutral branch failed
set -euo pipefail

cd "$(git rev-parse --show-toplevel)"
root=$PWD
base=${1:-main}
out=$root/runs/validation
mkdir -p "$out"
scripts/gate.sh "$base" > /dev/null || true   # fetches the pinned evalkit action once

branches=$(git for-each-ref --format='%(refname:short)' refs/heads/demo/ | sort)
[ -n "$branches" ] || { echo "no demo/* branches" >&2; exit 2; }

rows=""
caught=0; bad=0; alarms=0; neutral=0; wrong=0
for b in $branches; do
  name=${b#demo/}
  wt=$out/wt-$name
  git worktree remove --force "$wt" > /dev/null 2>&1 || true
  git worktree add --detach "$wt" "$b" > /dev/null 2>&1
  start=$(date +%s.%N)
  set +e
  (cd "$wt" && EVALKIT_ACTION=$root/.evalkit-action EVALKIT=$root/.venv/bin/evalkit \
     OUT=$out/$name scripts/gate.sh "$base" > "$out/$name.log" 2>&1)
  status=$?
  set -e
  secs=$(echo "$(date +%s.%N) - $start" | bc)
  git worktree remove --force "$wt" > /dev/null 2>&1 || true
  [ "$status" -gt 1 ] && { echo "$b: gate crashed (exit $status), see $out/$name.log" >&2; exit "$status"; }
  verdict=$([ "$status" -eq 0 ] && echo pass || echo FAIL)
  failed=$(grep -E '^\| [a-z_]+ \| fail \|' "$out/$name/comment.md" | cut -d'|' -f2 | xargs | tr ' ' ',' || true)
  case $name in
    bad-*) kind=bad; bad=$((bad + 1)); if [ "$status" -eq 1 ]; then caught=$((caught + 1)); else wrong=$((wrong + 1)); fi ;;
    *) kind=neutral; neutral=$((neutral + 1)); if [ "$status" -eq 1 ]; then alarms=$((alarms + 1)); wrong=$((wrong + 1)); fi ;;
  esac
  subject=$(git log -1 --format=%s "$b")
  rows+="| \`$b\` | $kind | $verdict | ${failed:-none} | $(printf '%.1f' "$secs") | $subject |"$'\n'
done

{
  echo "## Gate validation against \`$base\` ($(git rev-parse --short "$base"))"
  echo
  echo "| Branch | Kind | Gate | Failed rules | Seconds | Change |"
  echo "|---|---|---|---|---|---|"
  printf '%s' "$rows"
  echo
  echo "Regressions caught: **$caught/$bad**. False alarms: **$alarms/$neutral**."
} > "$root/runs/validation.md"
cat "$root/runs/validation.md"
[ "$wrong" -eq 0 ]
