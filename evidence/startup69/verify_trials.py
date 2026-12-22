"""Validate a local timing trace. Output durations only, never process IDs or notes."""
import json
from pathlib import Path
import sys


def require(condition, message):
    if not condition:
        raise ValueError(message)


def validate(events):
    by_kind = {}
    initial = None
    results = []
    for row in events:
        kind = row['kind']
        require(kind in ('cold', 'warm'), 'unexpected trial type')
        require(row['bootStable'] is True, 'simulator was still booting')
        require(row['foregroundBefore'] is False, 'not a foreground transition')
        require(row['pidAfter'] > 0, 'no process')
        if kind == 'warm':
            require(row['pidBefore'] == row['pidAfter'], 'warm process was replaced')
        else:
            require(row['pidBefore'] is None, 'cold app was already running')
        if initial is None:
            initial = row['baseline']
        require(len(initial) == 64 and row['baseline'] == initial == row['after'], 'data changed')
        require(row['settingsVisible'] is True, 'no response to first interaction')
        offsets = [row[k] for k in ('launchReturn', 'homeVisible', 'tapStart', 'tapEnd', 'settingsVisibleAt')]
        require(all(type(x) is int and x >= 0 for x in offsets), 'invalid monotonic offsets')
        require(offsets == sorted(offsets), 'timing out of order')
        require(row['homeVerified'] is True, 'missing ready frame')
        by_kind[kind] = 1 + by_kind.get(kind, 0)
        results.append(dict(kind=kind, trial=by_kind[kind], homeMs=offsets[1],
                            interactionUpperBoundMs=offsets[4], inputCommandMs=offsets[3]-offsets[2]))
    require(set(by_kind) == {'cold', 'warm'}, 'need both cold and warm trials')
    return results


if __name__ == '__main__':
    print(json.dumps(validate(json.loads(Path(sys.argv[1]).read_text())), indent=2))
