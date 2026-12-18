#!/bin/sh
# Checks that each faulty spec raises its own CS-AGENT check and each fixed spec does not.
# Usage: ./check.sh [path-to-clrsig]   (default: clrsig on the PATH)
bin="${1:-clrsig}"
status=0
for dir in cs-agent-*/; do
  id=$(echo "${dir%/}" | tr 'a-z' 'A-Z')
  faulty=$("$bin" agent-readiness "$dir/faulty.yaml" --format json 2>&1)
  fixed=$("$bin" agent-readiness "$dir/fixed.yaml" --format json 2>&1)
  if ! echo "$faulty" | grep -q "\"id\": \"$id\""; then echo "FAIL $id: the faulty spec does not raise it"; status=1; fi
  if echo "$fixed" | grep -q "\"id\": \"$id\""; then echo "FAIL $id: the fixed spec still raises it"; status=1; fi
done
[ $status -eq 0 ] && echo "All Agent Readiness specs behave as expected."
exit $status
