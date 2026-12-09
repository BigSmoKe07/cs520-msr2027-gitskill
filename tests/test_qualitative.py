"""Focused checks for the sampling, spread, and code-validation rules in Task 4."""

import math
import unittest

import duckdb

from scripts.classify_reused_skills import CATALOG_SIZE, CATEGORIES, HEAD, SAMPLE

VENDORED = "regexp_matches(path, '(^|/)(site-packages|node_modules)/')"


class SamplingTests(unittest.TestCase):
    def setUp(self):
        self.c = duckdb.connect()

    def tearDown(self):
        self.c.close()

    def rank(self):
        return '''row_number() OVER (ORDER BY repo_count DESC, owner_count DESC, content_hash)'''

    def test_ties_are_ranked_by_owner_count_then_by_hash(self):
        self.c.execute('''CREATE TABLE counts AS SELECT * FROM (VALUES
            ('bbb', 10, 1), ('aaa', 10, 1), ('ccc', 10, 4), ('ddd', 11, 1))
            t(content_hash, repo_count, owner_count)''')
        order = [r[0] for r in self.c.execute(
            f'SELECT content_hash FROM counts ORDER BY {self.rank()}').fetchall()]
        # Most repositories first; then more owners; then the hash, so the order is total.
        self.assertEqual(order, ['ddd', 'ccc', 'aaa', 'bbb'])

    def test_the_two_strata_are_disjoint_and_fill_the_expected_sizes(self):
        n = 10_000
        self.c.execute(f'''CREATE TABLE ranked AS
            SELECT md5(i::VARCHAR) AS content_hash, {n} - i AS repo_count, 1 AS owner_count,
                   row_number() OVER (ORDER BY {n} - i DESC, 1 DESC, md5(i::VARCHAR)) AS rank
            FROM range(1, {n} + 1) t(i)''')
        top1 = -(-n // 100)
        self.assertEqual(top1, math.ceil(n / 100))  # Same cutoff rule as Task 3.
        self.c.execute(f'''CREATE TABLE sample AS
            SELECT 'head' AS stratum, * FROM ranked WHERE rank <= {HEAD}
            UNION ALL
            (SELECT 'top1pct_sample', * FROM ranked WHERE rank > {HEAD} AND rank <= {top1}
             ORDER BY content_hash LIMIT {SAMPLE})''')
        sizes = dict(self.c.execute('SELECT stratum, count(*) FROM sample GROUP BY stratum').fetchall())
        self.assertEqual(sizes, {'head': HEAD, 'top1pct_sample': SAMPLE})
        overlap, total = self.c.execute('''SELECT count(*) - count(DISTINCT content_hash),
            count(*) FROM sample''').fetchone()
        self.assertEqual((overlap, total), (0, HEAD + SAMPLE))
        beyond = self.c.execute(f'SELECT count(*) FROM sample WHERE rank > {top1}').fetchone()[0]
        self.assertEqual(beyond, 0)  # Nothing outside the top 1% is ever sampled.

    def test_vendored_paths_match_only_a_whole_directory_name(self):
        self.c.execute('''CREATE TABLE files AS SELECT * FROM (VALUES
            ('node_modules/x/SKILL.md'), ('a/b/site-packages/y/SKILL.md'),
            ('my_node_modules/x/SKILL.md'), ('docs/node_modules.md'),
            ('skills/SKILL.md')) t(path)''')
        matched = sorted(r[0] for r in self.c.execute(
            f'SELECT path FROM files WHERE {VENDORED}').fetchall())
        self.assertEqual(matched, ['a/b/site-packages/y/SKILL.md', 'node_modules/x/SKILL.md'])

    def test_spread_is_catalog_only_from_half_the_repositories_up(self):
        self.c.execute(f'''CREATE TABLE repo_size AS SELECT * FROM (VALUES
            ('big', {CATALOG_SIZE}), ('bigger', {CATALOG_SIZE + 1}),
            ('small', {CATALOG_SIZE - 1})) t(repository_id, n_contents)''')
        self.c.execute('''CREATE TABLE pairs AS SELECT * FROM (VALUES
            ('half', 'big'), ('half', 'small'),
            ('mostly_projects', 'big'), ('mostly_projects', 'small'), ('mostly_projects', 'small'),
            ('all_catalog', 'big'), ('all_catalog', 'bigger'))
            t(content_hash, repository_id)''')
        spread = dict(self.c.execute(f'''SELECT content_hash,
            CASE WHEN avg((z.n_contents >= {CATALOG_SIZE})::INTEGER) >= 0.5
                 THEN 'catalog' ELSE 'projects' END
            FROM pairs p JOIN repo_size z USING (repository_id) GROUP BY content_hash''').fetchall())
        self.assertEqual(spread, {'half': 'catalog', 'mostly_projects': 'projects',
                                  'all_catalog': 'catalog'})

    def test_only_the_declared_categories_pass_validation(self):
        values = ', '.join(f"('{c}')" for c in CATEGORIES + ('made_up', 'Official_Example'))
        rejected = [r[0] for r in self.c.execute(
            f'SELECT category FROM (VALUES {values}) t(category) '
            f'WHERE category NOT IN {CATEGORIES}').fetchall()]
        self.assertEqual(sorted(rejected), ['Official_Example', 'made_up'])

    def test_stratum_shares_of_occurrences_sum_to_one(self):
        self.c.execute('''CREATE TABLE classified AS SELECT * FROM (VALUES
            ('head', 'official_example', 100), ('head', 'vendor_guidance', 300),
            ('top1pct_sample', 'community_collection', 7),
            ('top1pct_sample', 'project_specific', 3)) t(stratum, category, repo_count)''')
        totals = dict(self.c.execute('''SELECT stratum, sum(share) FROM (
            SELECT stratum, sum(repo_count) / sum(sum(repo_count)) OVER (PARTITION BY stratum) AS share
            FROM classified GROUP BY stratum, category) GROUP BY stratum''').fetchall())
        for stratum, total in totals.items():
            self.assertAlmostEqual(total, 1, msg=stratum)


if __name__ == '__main__':
    unittest.main()
