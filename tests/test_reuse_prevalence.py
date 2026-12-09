"""Focused checks for owner-count semantics and the distribution bins in Task 2."""

import unittest

import duckdb

from scripts.analyze_reuse_prevalence import require


BIN_CASE = '''CASE WHEN n = 0 THEN 0 WHEN n = 1 THEN 1 WHEN n = 2 THEN 2
    WHEN n <= 5 THEN 3 WHEN n <= 10 THEN 4 WHEN n <= 50 THEN 5
    WHEN n <= 100 THEN 6 ELSE 7 END'''
LABELS = ['0 (unknown)', '1', '2', '3–5', '6–10', '11–50', '51–100', '101+']


class PrevalenceTests(unittest.TestCase):
    def setUp(self):
        self.c = duckdb.connect()

    def tearDown(self):
        self.c.close()

    def counts(self, rows):
        values = ', '.join(f"('{h}', '{r}', {o})" for h, r, o in rows)
        self.c.execute(f'''CREATE OR REPLACE TABLE input AS
            SELECT content_hash, repository_id, nullif(trim(owner_id), '') AS known_owner
            FROM (VALUES {values}) t(content_hash, repository_id, owner_id)''')
        return dict((r[0], r[1:]) for r in self.c.execute('''SELECT content_hash,
            count(DISTINCT repository_id), count(DISTINCT known_owner),
            bool_or(known_owner IS NULL) FROM input GROUP BY content_hash''').fetchall())

    def test_blank_owner_counts_as_unknown_not_as_an_owner(self):
        counts = self.counts([('blank', 'alice/one', "'   '"), ('null', 'bob/two', 'NULL'),
                              ('known', 'carol/three', "'carol'")])
        self.assertEqual(counts['blank'], (1, 0, True))   # Blank is trimmed to NULL.
        self.assertEqual(counts['null'], (1, 0, True))
        self.assertEqual(counts['known'], (1, 1, False))

    def test_one_owner_with_two_repositories_is_reused_but_not_multi_owner(self):
        counts = self.counts([('shared', 'alice/one', "'alice'"), ('shared', 'alice/two', "'alice'")])
        repo_count, owner_count, missing = counts['shared']
        self.assertEqual((repo_count, owner_count, missing), (2, 1, False))
        self.assertGreaterEqual(repo_count, 2)   # Counted as reused,
        self.assertLess(owner_count, 2)          # but never as multi-owner.

    def test_prevalence_and_singleton_ratio_partition_the_contents(self):
        self.counts([('single', 'alice/one', "'alice'"),
                     ('reused', 'alice/one', "'alice'"), ('reused', 'bob/two', "'bob'")])
        self.c.execute('''CREATE TABLE counts AS SELECT content_hash,
            count(DISTINCT repository_id) AS repo_count FROM input GROUP BY content_hash''')
        prevalence, singleton, pairs, total = self.c.execute('''SELECT
            avg((repo_count >= 2)::INTEGER), avg((repo_count = 1)::INTEGER),
            sum(repo_count), count(*) FROM counts''').fetchone()
        self.assertAlmostEqual(prevalence + singleton, 1)
        self.assertEqual((pairs, total), (3, 2))  # Pair total matches the input rows.

    def test_conflicting_repository_owners_are_detected(self):
        self.counts([('a', 'alice/one', "'alice'"), ('b', 'alice/one', "'impostor'")])
        conflicts = self.c.execute('''SELECT count(*) FROM (SELECT repository_id FROM input
            GROUP BY repository_id HAVING count(DISTINCT known_owner) > 1)''').fetchone()[0]
        self.assertEqual(conflicts, 1)

    def test_every_count_falls_in_exactly_one_labelled_bin(self):
        cases = {0: 0, 1: 1, 2: 2, 3: 3, 5: 3, 6: 4, 10: 4, 11: 5,
                 50: 5, 51: 6, 100: 6, 101: 7, 951: 7}
        values = ', '.join(f'({n})' for n in cases)
        placed = dict(self.c.execute(
            f'SELECT n, {BIN_CASE} FROM (VALUES {values}) t(n)').fetchall())
        self.assertEqual(placed, cases)
        self.assertEqual(len(LABELS), max(cases.values()) + 1)

    def test_require_raises_with_its_message(self):
        require(True, 'never raised')
        with self.assertRaises(ValueError) as caught:
            require(False, 'Empty input.')
        self.assertEqual(str(caught.exception), 'Empty input.')


if __name__ == '__main__':
    unittest.main()
