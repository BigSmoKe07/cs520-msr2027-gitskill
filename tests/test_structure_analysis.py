"""Focused checks for exclusion semantics and body interval boundaries."""

import unittest

import duckdb

from scripts.analyze_structure import BODY_BINS, SCOPES


class StructureSelectionTests(unittest.TestCase):
    def test_missing_truncated_and_conflicting_are_distinct(self):
        c = duckdb.connect()
        c.execute('''CREATE TABLE features AS SELECT *,
            has_scripts IS NOT NULL AND has_references IS NOT NULL AS resources_known
            FROM (VALUES
            ('complete', 0, 1, 0, false),
            ('truncated', 1, 0, 1, false),
            ('missing', NULL, 0, 0, false),
            ('conflict', 1, 1, 0, true),
            ('unknown_truncation', 1, 0, NULL, false))
            t(id,has_scripts,has_references,composition_truncated,any_resource_conflict)''')
        expected = {
            'main_untruncated': {'complete', 'conflict'},
            'including_truncated': {'complete', 'conflict', 'truncated'},
            'untruncated_no_conflicts': {'complete'},
            'including_truncated_no_conflicts': {'complete', 'truncated'},
        }
        for scope, predicate in SCOPES.items():
            self.assertEqual({r[0] for r in c.execute(f'SELECT id FROM features WHERE {predicate}').fetchall()}, expected[scope])
        c.close()

    def test_body_boundaries_single_assignment(self):
        for value in [0, 499, 500, 999, 1000, 2499, 2500, 4999, 5000,
                      9999, 10000, 19999, 20000, 10000000]:
            self.assertEqual(sum(lo <= value and (hi is None or value < hi)
                                 for lo, hi in BODY_BINS), 1)


if __name__ == '__main__':
    unittest.main()
