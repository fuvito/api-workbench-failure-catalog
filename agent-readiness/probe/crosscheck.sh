#!/bin/sh
# Runs the deterministic report on each variant spec, so you can see which checks each variant raises.
# Usage: ./crosscheck.sh /path/to/clrsig
set -e
BIN="${1:-clrsig}"
cd "$(dirname "$0")/kit/specs"
for f in p*.json; do
  printf '%s: ' "$f"
  "$BIN" agent-readiness "$f" 2>&1 | grep -oE 'CS-AGENT-[0-9]+' | sort -u | tr '\n' ' ' || true
  echo
done
