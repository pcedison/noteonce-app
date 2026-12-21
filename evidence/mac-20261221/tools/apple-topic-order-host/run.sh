#!/usr/bin/env bash
set -euo pipefail
probe_plan_dir=$(cd "$(dirname "$0")" && pwd)
PYTHONDONTWRITEBYTECODE=1 exec python3 "$probe_plan_dir/runner.py" "$@"
