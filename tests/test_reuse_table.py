"""Focused checks for the deduplication and identifier rules in Task 1."""

import unittest

import duckdb


HASH = 'a1b2c3d4e5' * 4      # 40 lowercase hexadecimal characters
OTHER_HASH = 'f0' * 20

INVALID = """content_hash IS NULL OR trim(content_hash) = ''
    OR repository_id IS NULL OR trim(repository_id) = ''
    OR owner_id IS NULL OR trim(owner_id) = ''
    OR NOT regexp_full_match(content_hash, '[0-9a-f]{40}')"""


class ReuseTableTests(unittest.TestCase):
    def setUp(self):
        self.c = duckdb.connect()

    def tearDown(self):
        self.c.close()

    def test_repeats_inside_one_repository_collapse_but_repositories_do_not(self):
        # The same file twice in one repository is one occurrence; two repositories are two.
        self.c.execute(f'''CREATE TABLE occurrences AS SELECT * FROM (VALUES
            ('{HASH}', 'alice/one', 'alice'),
            ('{HASH}', 'alice/one', 'alice'),
            ('{HASH}', 'bob/two', 'bob'))
            t(content_hash, repository_id, owner_id)''')
        rows = self.c.execute('''SELECT content_hash, count(*) AS n,
            count(DISTINCT repository_id) AS repos
            FROM (SELECT DISTINCT * FROM occurrences) GROUP BY content_hash''').fetchall()
        self.assertEqual(rows, [(HASH, 2, 2)])

    def test_identifier_check_accepts_only_lowercase_forty_character_hashes(self):
        # Each row carries its own label, so a failure names the row that slipped through.
        self.c.execute(f'''CREATE TABLE occurrences AS SELECT * FROM (VALUES
            ('{HASH}', 'valid', 'alice'),
            ('{HASH.upper()}', 'uppercase', 'alice'),
            ('{'a' * 39}', 'too_short', 'alice'),
            ('{'a' * 41}', 'too_long', 'alice'),
            ('{'g' * 40}', 'not_hexadecimal', 'alice'),
            ('{HASH}', '   ', 'blank_repository'),
            ('{HASH}', 'missing_owner', NULL))
            t(content_hash, repository_id, owner_id)''')
        kept = sorted(r[0] for r in self.c.execute(
            f'SELECT repository_id FROM occurrences WHERE NOT ({INVALID})').fetchall())
        self.assertEqual(kept, ['valid'])

    def test_metadata_join_keeps_every_occurrence_so_the_count_check_can_fail(self):
        self.c.execute(f'''CREATE TABLE artifacts AS SELECT * FROM (VALUES
            ('{HASH}', 'alice/one'), ('{OTHER_HASH}', 'ghost/missing'))
            t(file_sha, repo_full_name)''')
        self.c.execute("CREATE TABLE repos AS SELECT * FROM (VALUES ('alice/one', 'alice')) t(full_name, owner)")
        joined = self.c.execute('''SELECT count(*), count(*) FILTER(WHERE r.owner IS NULL)
            FROM artifacts a LEFT JOIN repos r ON a.repo_full_name = r.full_name''').fetchone()
        unmatched = self.c.execute('''SELECT count(*) FROM artifacts a
            ANTI JOIN repos r ON a.repo_full_name = r.full_name''').fetchone()[0]
        self.assertEqual(joined, (2, 1))  # No row is dropped, so the row count stays equal.
        self.assertEqual(unmatched, 1)    # The anti join is what reports the gap.

    def test_duplicate_repository_metadata_keys_are_detected(self):
        self.c.execute('''CREATE TABLE repos AS SELECT * FROM (VALUES
            ('alice/one', 'alice'), ('alice/one', 'alice'), ('bob/two', 'bob'))
            t(full_name, owner)''')
        duplicates = self.c.execute('''SELECT count(*) FROM (
            SELECT full_name FROM repos GROUP BY full_name HAVING count(*) > 1)''').fetchone()[0]
        self.assertEqual(duplicates, 1)


if __name__ == '__main__':
    unittest.main()
