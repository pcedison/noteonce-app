#!/usr/bin/env bash
set -euo pipefail
source_dir=$(cd "$(dirname "$0")/.." && pwd)
probe_dir=$(mktemp -d "${TMPDIR:-/tmp}/noteonce-query-diagnostics.XXXXXX")
trap 'rm -rf "$probe_dir"' EXIT
xcrun swiftc -sdk "$(xcrun --sdk macosx --show-sdk-path)" -D DEBUG -parse-as-library "$source_dir/QueryDiagnostics.swift" "$source_dir/tests/QueryDiagnosticsTests.swift" -o "$probe_dir/diagnostics"
"$probe_dir/diagnostics"
xcrun swiftc -sdk "$(xcrun --sdk macosx --show-sdk-path)" -D DEBUG -parse-as-library "$source_dir/QueryAvailabilityDiagnostics.swift" "$source_dir/tests/QueryAvailabilityDiagnosticsTests.swift" -o "$probe_dir/availability"
"$probe_dir/availability"
# Typecheck the actual simulator-only logger at the minimum supported model OS.
# No app build, simulator launch, or model access is involved.
sim_sdk=$(xcrun --sdk iphonesimulator --show-sdk-path)
cat > "$probe_dir/SDKCheck.swift" <<'SWIFT'
import FoundationModels
@available(iOS 26.0, *)
func checkAvailabilityAPI(_ value: SystemLanguageModel.Availability) {
  QueryAvailabilityDiagnostics.log(value, supportsZhHantTW: false)
}
SWIFT
xcrun swiftc -sdk "$sim_sdk" -target arm64-apple-ios26.0-simulator -D DEBUG -typecheck "$source_dir/QueryAvailabilityDiagnostics.swift" "$probe_dir/SDKCheck.swift"
# A duplicate type compiles only when the entire diagnostic helper is absent.
printf '%s\n' 'enum QueryAvailabilityDiagnostics {}' > "$probe_dir/ReleaseCheck.swift"
xcrun swiftc -sdk "$sim_sdk" -target arm64-apple-ios26.0-simulator -typecheck "$source_dir/QueryAvailabilityDiagnostics.swift" "$probe_dir/ReleaseCheck.swift"
printf '%s\n' 'PASS: simulator SDK availability API and Release diagnostic exclusion'
