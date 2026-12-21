#!/usr/bin/env bash
set -euo pipefail
source_dir=$(cd "$(dirname "$0")/.." && pwd)
probe_dir=$(mktemp -d "${TMPDIR:-/tmp}/noteonce-query-diagnostics.XXXXXX")
trap 'rm -rf "$probe_dir"' EXIT
xcrun swiftc -sdk "$(xcrun --sdk macosx --show-sdk-path)" -D DEBUG -parse-as-library "$source_dir/QueryDiagnostics.swift" "$source_dir/tests/QueryDiagnosticsTests.swift" -o "$probe_dir/diagnostics"
"$probe_dir/diagnostics"
