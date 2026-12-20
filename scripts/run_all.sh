#!/bin/zsh
# Runs every season in order. Safe to start at any time: finished work is skipped.
# Exits 0 only when all seasons are complete, so launchd knows whether to restart us.
cd "$(dirname "$0")/.." || exit 1
rc=0
for season in Q1 Q2 Q3 Q4; do
  /Users/amir.rahnama@m10s.io/.local/bin/uv run python scripts/transcribe.py --season "$season" || rc=1
  echo "=== $season finished (rc so far: $rc) at $(date) ==="
done
exit $rc
