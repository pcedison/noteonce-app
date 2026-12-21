#!/usr/bin/env python3
"""Select from simctl JSON only. Never boot, modify, or download a runtime."""
import argparse
import json
import pathlib
import re


def version(value):
    if not isinstance(value, str) or not re.fullmatch(r"[0-9]{1,3}(?:\.[0-9]{1,3}){0,2}", value):
        return None
    parts = tuple(int(part) for part in value.split("."))
    return parts + (0,) * (3 - len(parts))


def select_simulator(devices, runtimes, sdk_version, os_version):
    sdk, host = version(sdk_version), version(os_version)
    report = {"event": "simulator-selection", "hostOSVersion": list(host or (0, 0, 0)),
              "sdkVersion": list(sdk or (0, 0, 0)), "runtimes": [], "devices": [],
              "invalidRuntimeCount": 0, "invalidDeviceCount": 0,
              "selected": None, "reason": "no-available-ios26-iphone"}
    if sdk is None or host is None:
        report["reason"] = "invalid-version-input"
        return report
    if not isinstance(devices, dict) or not isinstance(devices.get("devices"), dict) or not isinstance(runtimes, dict) or not isinstance(runtimes.get("runtimes"), list):
        report["reason"] = "invalid-inventory"
        return report
    known, seen = {}, set()
    for item in runtimes["runtimes"]:
        if not isinstance(item, dict):
            report["invalidRuntimeCount"] += 1
            continue
        identifier = item.get("identifier")
        if not isinstance(identifier, str) or not identifier.startswith("com.apple.CoreSimulator.SimRuntime.iOS-"):
            continue
        match = re.fullmatch(r"com\.apple\.CoreSimulator\.SimRuntime\.iOS-([0-9]{1,3}(?:-[0-9]{1,3}){0,2})", identifier)
        current = version(item.get("version"))
        identifier_parts = tuple(int(part) for part in match[1].split("-")) if match else ()
        # Runtime identifiers may omit the patch; JSON version is authoritative.
        if match is None or current is None or current[:len(identifier_parts)] != identifier_parts or identifier in seen:
            report["invalidRuntimeCount"] += 1
            known.pop(identifier, None)
            continue
        seen.add(identifier)
        known[identifier] = {"version": list(current), "available": item.get("isAvailable") is True}
    report["runtimes"] = sorted(known.values(), key=lambda item: item["version"])
    candidates = []
    for identifier, items in devices["devices"].items():
        if not isinstance(items, list):
            report["invalidDeviceCount"] += 1
            continue
        for item in items:
            if not isinstance(item, dict):
                report["invalidDeviceCount"] += 1
                continue
            device_type = item.get("deviceTypeIdentifier")
            if not isinstance(device_type, str) or not re.fullmatch(r"com\.apple\.CoreSimulator\.SimDeviceType\.iPhone-[A-Za-z0-9-]+", device_type):
                continue
            udid = item.get("udid")
            if identifier not in known or not isinstance(udid, str) or not re.fullmatch(r"[0-9A-Fa-f]{8}(?:-[0-9A-Fa-f]{4}){3}-[0-9A-Fa-f]{12}", udid):
                report["invalidDeviceCount"] += 1
                continue
            current = known[identifier]
            entry = {"udid": udid.upper(), "runtimeVersion": current["version"],
                     "available": item.get("isAvailable") is True}
            report["devices"].append(entry)
            if entry["available"] and current["available"] and current["version"][0] >= 26:
                candidates.append(entry)
    report["devices"].sort(key=lambda item: (item["runtimeVersion"], item["udid"]))
    matching = [item for item in candidates if tuple(item["runtimeVersion"][:2]) == sdk[:2]]
    eligible = matching or candidates
    if eligible:
        # Stable UDID tie-break, then numeric runtime descending (26.10 > 26.9).
        selected = sorted(eligible, key=lambda item: item["udid"])
        selected.sort(key=lambda item: item["runtimeVersion"], reverse=True)
        chosen = selected[0]
        report["selected"] = {"udid": chosen["udid"], "runtimeVersion": chosen["runtimeVersion"], "sdkMatch": bool(matching)}
        report["reason"] = "sdk-major-minor-match" if matching else "latest-available-sdk-mismatch"
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ["devices", "runtimes", "sdk-version", "os-version", "selection-output"]:
        parser.add_argument("--" + name, required=True)
    args = parser.parse_args()
    try:
        devices = json.loads(pathlib.Path(args.devices).read_text())
        runtimes = json.loads(pathlib.Path(args.runtimes).read_text())
    except (OSError, ValueError):
        devices, runtimes = None, None
    report = select_simulator(devices, runtimes, args.sdk_version, args.os_version)
    if report["selected"]:
        try:
            pathlib.Path(args.selection_output).write_text(report["selected"]["udid"] + "\n")
        except OSError:
            report["selected"], report["reason"] = None, "selection-output-unwritable"
    print(json.dumps(report, separators=(",", ":"), sort_keys=True))
    return 0 if report["selected"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
