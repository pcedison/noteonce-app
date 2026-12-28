#!/usr/bin/env bash
# Run the browser suites against the page that actually ships, not only the lab page.
# Usage: ci/core_regression.sh [suite...]
set -euo pipefail
root="$(cd "$(dirname "$0")/.." && pwd)"
work="$(mktemp -d)"
trap 'rm -rf "$work"' EXIT
python3 "$root/R1-05/core_profile.py" "$work/core" >/dev/null
mkdir "$work/site"
cp -R "$root/R1-05/regression" "$work/site/regression"
cp "$work/core/source/trial.html" "$work/site/index.html"
[ ! -d "$root/R1-05/tools" ] || ln -s "$root/R1-05/tools" "$work/site/tools"
sha256sum "$work/site/index.html"
cd "$work/site/regression"
status=0
for suite in "${@:-durability recovery audit extended more safety resilience taps panels killed}"; do
  for name in $suite; do
    if python3 "$name.py" "$name" >"$work/$name.log" 2>&1; then echo "PASS $name"; else echo "FAIL $name"; tail -n 40 "$work/$name.log"; status=1; fi
  done
done
exit "$status"
