"""Check which setup distances are found and which ones fail."""
import copy
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import check_measurements
from check_measurements import check, setup_distances

EVEN = {'table': {'width': 72, 'height': 60},
        'zones': [{'id': 'south', 'x': 8, 'y': 0, 'width': 32, 'height': 22},
                  {'id': 'east', 'x': 50, 'y': 48, 'width': 16, 'height': 6}],
        'movements': [{'id': 'road', 'edge': 'top', 'mode': 'point', 'at': 54},
                      {'id': 'flank', 'edge': 'left', 'mode': 'frontage', 'span': [12, 40]}],
        'objectives': [{'name': 'Hill', 'at': [24, 20]}, {'name': 'Junction', 'at': [58, 32]}],
        'objective_control_radius': 4}
ACCEPTED = {'item': 'south depth', 'inches': 23, 'reason': 'stops at the river', 'accepted': '2026-12-26'}


class SetupDistanceTests(unittest.TestCase):
    def setUp(self):
        self.source = copy.deepcopy(EVEN)

    def failures(self):
        return check(self.source)[1]

    def test_lists_each_distance_from_the_nearest_edge(self):
        self.assertEqual(dict(setup_distances(self.source)), {
            'south width': 32, 'south depth': 22, 'south from left edge': 8,
            'east width': 16, 'east depth': 6, 'east from right edge': 6, 'east from top edge': 6,
            'road entry point from right end of top edge': 18,
            'flank frontage width': 28, 'flank frontage start from bottom end of left edge': 12,
            'flank frontage end from top end of left edge': 20,
            'Hill from left edge': 24, 'Hill from bottom edge': 20,
            'Junction from right edge': 14, 'Junction from top edge': 28,
            'objective control radius': 4})
        self.assertEqual(self.failures(), [])

    def test_ties_use_left_and_bottom(self):
        self.source['objectives'] = [{'name': 'Center', 'at': [36, 30]}]
        items = dict(setup_distances(self.source))
        self.assertEqual((items['Center from left edge'], items['Center from bottom edge']), (36, 30))

    def test_each_kind_of_odd_or_fractional_distance_fails(self):
        for path, value in [(('zones', 0, 'width'), 31), (('zones', 0, 'height'), 22.5), (('zones', 0, 'x'), 9),
                            (('movements', 0, 'at'), 53), (('movements', 1, 'span'), [12, 41]),
                            (('objectives', 1, 'at'), [58, 33]), (('objectives', 0, 'control_radius'), 3),
                            (('objective_control_radius',), 3), (('table', 'width'), 71)]:
            with self.subTest(path=path):
                self.setUp()
                target = self.source
                for key in path[:-1]:
                    target = target[key]
                target[path[-1]] = value
                self.assertTrue(self.failures())

    def test_accepted_odd_distance_needs_matching_item_length_reason_and_date(self):
        self.source['zones'][0]['height'] = 23
        self.assertEqual(len(self.failures()), 1)
        self.source['accepted_odd_measurements'] = [ACCEPTED]
        self.assertEqual(self.failures(), [])
        for change in ({'item': 'south width'}, {'inches': 21}):
            with self.subTest(change=change):
                self.source['accepted_odd_measurements'] = [{**ACCEPTED, **change}]
                self.assertEqual(len(self.failures()), 2)
        for change in ({'reason': ' '}, {'accepted': 'yes'}, {'accepted': None}):
            with self.subTest(change=change):
                self.source['accepted_odd_measurements'] = [{**ACCEPTED, **change}]
                with self.assertRaises(ValueError):
                    check(self.source)

    def test_fractional_offsets_carry_no_floating_point_residue(self):
        self.source['zones'] = [{'id': 'u', 'x': 8, 'y': 42.4, 'width': 18, 'height': 12.4},
                                {'id': 'v', 'x': 57.7, 'y': 0, 'width': 14.3, 'height': 12}]
        self.source['accepted_odd_measurements'] = [{**ACCEPTED, 'item': item, 'inches': inches} for item, inches in
                                                    [('u depth', 12.4), ('u from top edge', 5.2), ('v width', 14.3)]]
        self.assertEqual(self.failures(), [])

    def test_irregular_zone_skips_only_agreed_natural_corners(self):
        zone = {'id': 'bank', 'points': [[0, 0], [20, 0], [19.3, 11.7], [0, 14]]}
        self.source['zones'] = [zone]
        self.assertEqual(len(self.failures()), 2)
        zone['natural_boundary'] = {'points': [2], 'defined_as': 'south bank of the river'}
        with self.assertRaises(ValueError):
            check(self.source)
        zone['natural_boundary']['accepted'] = '2026-12-26'
        self.assertEqual(self.failures(), [])
        zone['points'][3] = [0, 13]
        self.assertEqual(len(self.failures()), 1)

    def test_unreadable_geometry_is_never_passed(self):
        for key, value in [('zones', [{'id': 'round', 'radius': 4}]), ('objectives', [{'name': 'Area'}]),
                           ('movements', [{'id': 'a', 'edge': 'top', 'mode': 'arc', 'at': 4}]),
                           ('table', {'width': float('nan'), 'height': 60})]:
            with self.subTest(key=key):
                self.setUp()
                self.source[key] = value
                with self.assertRaises(ValueError):
                    check(self.source)
        self.setUp()
        self.source['zones'][0]['x'] = 44
        self.assertTrue(self.failures())

    def test_command_line_exit_codes(self):
        odd = copy.deepcopy(EVEN)
        odd['zones'][0]['height'] = 23
        for text, code in [(json.dumps(EVEN), 0), (json.dumps(odd), 1), ('{}', 2), ('{"table": 1', 2),
                           ('{"table": {"width": 72, "height": 60}, "zones": [{}]}', 2)]:
            with self.subTest(code=code), tempfile.TemporaryDirectory() as folder:
                path = Path(folder) / 'map.json'
                path.write_text(text, encoding='utf-8')
                run = subprocess.run([sys.executable, check_measurements.__file__, str(path)], capture_output=True, text=True)
                self.assertEqual(run.returncode, code, run.stdout + run.stderr)


if __name__ == '__main__':
    unittest.main()
