"""List a map source's setup distances and fail on any that is not an even whole number.

Reads the same JSON map source as validate_presentation.py. Coordinates are in table inches
from the bottom left corner. Fields used:

- table: width and height
- zones: id, plus x, y, width and height, or points for an irregular zone
- movements: id, edge, and mode "point" with at, or mode "frontage" with span
- objectives: name and at, with an optional control_radius
- objective_control_radius: the radius for every objective without its own

An irregular zone may record corners that follow natural terrain, once the user has agreed
how that boundary is defined. The check skips those corners:

    "natural_boundary": {"points": [2, 3], "defined_as": "north bank of the river",
                         "accepted": "2026-12-26"}

An odd distance passes only when the user accepted it and the source records it. Copy the
item text from this script's output:

    "accepted_odd_measurements": [{"item": "north-zone depth", "inches": 7,
                                   "reason": "stops at the cliff", "accepted": "2026-12-26"}]
"""
from __future__ import annotations

import argparse
import datetime
import json
import math
from pathlib import Path


def number(value, where: str) -> float:
    if not isinstance(value, (int, float)) or isinstance(value, bool) or not math.isfinite(value):
        raise ValueError(f'{where} must be a finite number; found {value!r}')
    return value


def pair(value, where: str) -> tuple[float, float]:
    if not isinstance(value, (list, tuple)) or len(value) != 2:
        raise ValueError(f'{where} must hold two numbers; found {value!r}')
    return number(value[0], where), number(value[1], where)


def minus(a: float, b: float) -> float:
    """Subtract without leaving a floating-point residue, such as 5.200000000000001."""
    return round(a - b, 6)


def is_even(value: float) -> bool:
    return math.isclose(value / 2, round(value / 2), abs_tol=1e-6)


def nearest(value: float, size: float, low: str, high: str) -> tuple[float, str]:
    """Distance from the nearer edge. Ties go to the left or bottom edge."""
    return (value, low) if value <= minus(size, value) else (minus(size, value), high)


def confirmed(record: dict, text_key: str, where: str) -> None:
    """Require the recorded explanation and the date the user accepted it."""
    if not isinstance(record.get(text_key), str) or not record[text_key].strip():
        raise ValueError(f'{where} needs "{text_key}"')
    try:
        datetime.date.fromisoformat(record.get('accepted'))
    except (TypeError, ValueError):
        raise ValueError(f'{where} needs "accepted", the date the user accepted it, as YYYY-MM-DD') from None


def zone_distances(zone: dict, name: str, width: float, height: float) -> list[tuple[str, float]]:
    found = []
    if 'points' in zone:
        corners = [pair(p, f'{name} corner {i}') for i, p in enumerate(zone['points'])]
        natural = zone.get('natural_boundary')
        skipped = set()
        if natural is not None:
            confirmed(natural, 'defined_as', f'{name} natural_boundary')
            skipped = set(natural.get('points', []))
            if not skipped or skipped - set(range(len(corners))):
                raise ValueError(f'{name} natural_boundary "points" must list corner numbers from 0')
        for i, (x, y) in enumerate(corners):
            if i in skipped:
                continue
            for value, edge in (nearest(x, width, 'left', 'right'), nearest(y, height, 'bottom', 'top')):
                if value:
                    found.append((f'{name} corner {i} from {edge} edge', value))
        return found
    x, y, w, h = (number(zone.get(k), f'{name} {k}') for k in ('x', 'y', 'width', 'height'))
    found += [(f'{name} width', w), (f'{name} depth', h)]
    for near, far, low, high in ((x, minus(width, x + w), 'left', 'right'), (y, minus(height, y + h), 'bottom', 'top')):
        if near and far:  # a zone that touches an edge has no offset on that axis
            value, edge = (near, low) if near <= far else (far, high)
            found.append((f'{name} from {edge} edge', value))
    return found


def setup_distances(source: dict) -> list[tuple[str, float]]:
    """Return every setup distance as an item name and its length in inches."""
    if not isinstance(source, dict) or not isinstance(source.get('table'), dict):
        raise ValueError('the source must be an object with a table')
    width, height = (number(source['table'].get(k), f'table {k}') for k in ('width', 'height'))
    found = []
    for zone in source.get('zones', []):
        found += zone_distances(zone, zone['id'], width, height)
    for move in source.get('movements', []):
        name, edge, mode = move['id'], move.get('edge'), move.get('mode')
        if edge in ('top', 'bottom'):
            size, low, high = width, 'left', 'right'
        elif edge in ('left', 'right'):
            size, low, high = height, 'bottom', 'top'
        else:
            raise ValueError(f'{name} edge must be top, bottom, left or right; found {edge!r}')
        if mode == 'point':
            ends = {'entry point': number(move.get('at'), f'{name} at')}
        elif mode == 'frontage':
            start, end = pair(move.get('span'), f'{name} span')
            found.append((f'{name} frontage width', abs(minus(end, start))))
            ends = {'frontage start': start, 'frontage end': end}
        else:
            raise ValueError(f'{name} mode must be point or frontage; found {mode!r}')
        for label, at in ends.items():
            value, corner = nearest(at, size, low, high)
            if value:
                found.append((f'{name} {label} from {corner} end of {edge} edge', value))
    for objective in source.get('objectives', []):
        name = objective['name']
        x, y = pair(objective.get('at'), f'{name} at')
        for value, edge in (nearest(x, width, 'left', 'right'), nearest(y, height, 'bottom', 'top')):
            found.append((f'{name} from {edge} edge', value))
        if 'control_radius' in objective:
            found.append((f'{name} control radius', number(objective['control_radius'], f'{name} control_radius')))
    if 'objective_control_radius' in source:
        found.append(('objective control radius', number(source['objective_control_radius'], 'objective_control_radius')))
    return found


def check(source: dict) -> tuple[list[tuple[str, float]], list[str]]:
    """Return the setup distances and the reasons the source fails."""
    distances = setup_distances(source)
    failures = [f'{item} is {value:g}", which is outside the table' for item, value in distances if value < 0]
    accepted = set()
    for i, record in enumerate(source.get('accepted_odd_measurements', [])):
        where = f'accepted_odd_measurements entry {i}'
        confirmed(record, 'reason', where)
        accepted.add((record.get('item'), number(record.get('inches'), f'{where} inches')))
    # A table with an odd side cannot give even distances from both of its opposite edges.
    checked = [(f'table {k}', source['table'][k]) for k in ('width', 'height')] + distances
    odd = {(item, value) for item, value in checked if not is_even(value)}
    failures += [f'{item} is {value:g}". Move it to an even number, or ask the user.'
                 for item, value in checked if (item, value) in odd - accepted]
    failures += [f'accepted_odd_measurements lists {item!r} at {value:g}", but the map has no such odd distance'
                 for item, value in sorted(accepted - odd, key=str)]
    return distances, failures


def main() -> int:
    parser = argparse.ArgumentParser(description='List setup distances and fail on odd or fractional ones.')
    parser.add_argument('source', type=Path)
    args = parser.parse_args()
    try:
        source = json.loads(args.source.read_text(encoding='utf-8-sig'))
        distances, failures = check(source)
    except KeyError as exc:
        parser.exit(2, f'Cannot check source: a zone, movement or objective has no {exc}\n')
    except (OSError, ValueError, TypeError, AttributeError) as exc:
        parser.exit(2, f'Cannot check source: {exc}\n')
    for item, value in distances:
        print(f'{value:g}"\t{item}')
    if source.get('objectives') and not any('control radius' in item for item, _ in distances):
        print('Note: the source records no objective control radius. Add it if the scenario sets one.')
    for failure in failures:
        print('FAIL:', failure)
    if not failures:
        print('Every listed distance is even or accepted. Compare this list with the map labels and the scenario text.')
    return 1 if failures else 0


if __name__ == '__main__':
    raise SystemExit(main())
