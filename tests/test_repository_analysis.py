"""Focused checks for repository aggregation rules; full-data checks live in the script."""

import unittest

import duckdb

from scripts.analyze_repositories import AGE_BINS, SCOPES, STAR_BINS, bin_label


class RepositoryAggregationTests(unittest.TestCase):
    def setUp(self):
        self.c = duckdb.connect()

    def tearDown(self):
        self.c.close()

    def test_modal_language_breaks_ties_alphabetically(self):
        self.c.execute('''CREATE TABLE content_repos AS SELECT * FROM (VALUES
            ('tie', 'Rust'), ('tie', 'Go'),
            ('clear', 'Go'), ('clear', 'Rust'), ('clear', 'Rust'),
            ('none_only', 'none'),
            ('unknown', NULL)) t(content_hash, language)''')
        picked = dict(self.c.execute('''SELECT content_hash, language FROM (
            SELECT content_hash, language, count(*) AS n,
                row_number() OVER(PARTITION BY content_hash
                    ORDER BY count(*) DESC, language ASC) AS rk
            FROM content_repos WHERE language IS NOT NULL GROUP BY content_hash, language)
            WHERE rk = 1''').fetchall())
        self.assertEqual(picked, {'tie': 'Go', 'clear': 'Rust', 'none_only': 'none'})
        self.assertNotIn('unknown', picked)  # No known language stays NULL, not 'none'.

    def test_a_content_in_two_repositories_with_two_languages_is_flagged_tied(self):
        # This is why the mode is unusable: there is no majority to find, so the
        # alphabetical tie-break decides it.
        self.c.execute('''CREATE TABLE content_repos AS SELECT * FROM (VALUES
            ('two_languages', 'Rust'), ('two_languages', 'Go'),
            ('clear', 'Go'), ('clear', 'Rust'), ('clear', 'Rust'),
            ('single', 'Go')) t(content_hash, language)''')
        tied = dict(self.c.execute('''WITH counted AS (
                SELECT content_hash, language, count(*) AS n
                FROM content_repos WHERE language IS NOT NULL GROUP BY 1, 2),
            marked AS (
                SELECT content_hash, n, max(n) OVER(PARTITION BY content_hash) AS top_n
                FROM counted)
            SELECT content_hash, count(*) FILTER(WHERE n = top_n) > 1
            FROM marked GROUP BY content_hash''').fetchall())
        self.assertEqual(tied, {'two_languages': True, 'clear': False, 'single': False})

    def test_the_null_mode_follows_the_same_tie_break_as_the_real_one(self):
        self.c.execute('''CREATE TABLE shuffled_rows AS SELECT * FROM (VALUES
            ('tie', 'Rust'), ('tie', 'Go'),
            ('clear', 'Go'), ('clear', 'Rust'), ('clear', 'Rust'),
            ('unknown', NULL)) t(content_hash, shuffled_language)''')
        picked = dict(self.c.execute('''SELECT content_hash, shuffled_language FROM (
            SELECT content_hash, shuffled_language, count(*) AS n_repos,
                row_number() OVER(PARTITION BY content_hash
                    ORDER BY count(*) DESC, shuffled_language ASC) AS rk
            FROM shuffled_rows WHERE shuffled_language IS NOT NULL
            GROUP BY content_hash, shuffled_language) WHERE rk = 1''').fetchall())
        self.assertEqual(picked, {'tie': 'Go', 'clear': 'Rust'})

    def test_permuting_languages_keeps_every_language_count(self):
        self.c.execute('''CREATE TABLE numbered AS SELECT * FROM (VALUES
            (1, 'Go'), (2, 'Go'), (3, 'Rust'), (4, NULL), (5, 'Python'))
            t(rn, language)''')
        self.c.execute('''CREATE TABLE permuted AS SELECT language AS shuffled_language,
            row_number() OVER(ORDER BY hash(rn * 2654435761 + 20261209), rn) AS language_rn
            FROM numbered''')
        multiset = '''SELECT list_sort(list(language || ':' || n)) FROM (
            SELECT {column} AS language, count(*) AS n FROM {table}
            WHERE {column} IS NOT NULL GROUP BY {column})'''
        before = self.c.execute(multiset.format(column='language', table='numbered')).fetchone()[0]
        after = self.c.execute(multiset.format(column='shuffled_language', table='permuted')).fetchone()[0]
        self.assertEqual(after, before)
        self.assertEqual(sorted(before), ['Go:2', 'Python:1', 'Rust:1'])

    def test_median_resists_one_popular_copy_while_maximum_does_not(self):
        self.c.execute("""CREATE TABLE content_repos AS SELECT * FROM (VALUES
            ('a', 0), ('a', 0), ('a', 0), ('a', 90000)) t(content_hash, stars)""")
        median, maximum = self.c.execute('''SELECT median(stars), max(stars)
            FROM content_repos WHERE content_hash = 'a' ''').fetchall()[0]
        self.assertEqual((median, maximum), (0, 90000))

    def test_missing_metadata_is_excluded_not_counted_as_zero(self):
        self.c.execute('''CREATE TABLE content_repos AS SELECT * FROM (VALUES
            ('a', 10), ('a', NULL)) t(content_hash, stars)''')
        n_repos, with_metadata, median = self.c.execute('''SELECT count(*),
            count(*) FILTER(WHERE stars IS NOT NULL), median(stars) FROM content_repos''').fetchall()[0]
        self.assertEqual((n_repos, with_metadata, median), (2, 1, 10))

    def test_scope_predicates_select_the_intended_contents(self):
        # unknown_fork has a repository with no metadata, so it is not a known fork.
        self.c.execute('''CREATE TABLE features AS SELECT * FROM (VALUES
            ('single', 1, 1, 0),
            ('one_owner_two_repos', 2, 1, 0),
            ('two_owners', 3, 2, 0),
            ('forked', 2, 2, 1),
            ('unknown_fork', 2, 2, 0),
            ('very_reused', 50, 40, 0))
            t(id, repo_count, owner_count, fork_repo_count)''')
        every = {'single', 'one_owner_two_repos', 'two_owners', 'forked', 'unknown_fork', 'very_reused'}
        expected = {
            'all_contents': every,
            'reused_only': every - {'single'},
            'multi_owner_only': {'two_owners', 'forked', 'unknown_fork', 'very_reused'},
            'excluding_above_p99_reuse': every - {'very_reused'},
            'no_known_forks': every - {'forked'},
        }
        self.assertEqual(set(SCOPES), set(expected))
        for scope, predicate in SCOPES.items():
            selected = {r[0] for r in self.c.execute(
                f'SELECT id FROM features WHERE {predicate.format(p99=13)}').fetchall()}
            self.assertEqual(selected, expected[scope], scope)

    def test_bins_assign_every_value_exactly_once(self):
        for bins, values in [(STAR_BINS, [0, 1, 9, 10, 99, 100, 999, 1000, 9999, 10000, 383040]),
                             (AGE_BINS, [0, 179, 180, 364, 365, 729, 730, 1459, 1460, 2919, 2920, 7000])]:
            for value in values:
                self.assertEqual(sum(lo <= value and (hi is None or value < hi)
                                     for lo, hi in bins), 1, value)

    def test_bin_labels_are_distinct_and_mark_the_open_interval(self):
        labels = [bin_label(lo, hi) for lo, hi in STAR_BINS]
        self.assertEqual(len(set(labels)), len(labels))
        self.assertTrue(labels[-1].endswith('+'))


if __name__ == '__main__':
    unittest.main()
