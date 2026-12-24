#!/bin/bash
set -uo pipefail
echo "Without pubjail:"; cat "$RUNNER_TEMP/outside.txt"
if grep -q '^blocked' "$RUNNER_TEMP/outside.txt"; then echo "FAIL  the test itself does not work"; exit 1; fi
FOUND=$(find "$HOME/.pubjail" -maxdepth 6 -name probe.txt -not -path '*/flutter/*' 2>/dev/null | head -1)
if [ -z "$FOUND" ]; then echo "FAIL  the planted code did not run"; exit 1; fi
echo "With pubjail:"; cat "$FOUND"
[ "$(grep -c '^blocked' "$FOUND")" = 7 ] && ! grep -q '^got' "$FOUND" || { echo "FAIL  a build reached something it must not"; exit 1; }
echo "ok    planted code reached nothing"
