"""Focused checks for the Gini coefficient and the exact integer cutoffs in Task 3."""

import math
import unittest
from fractions import Fraction

import numpy as np

from scripts.analyze_reuse_concentration import TOP_COUNTS, TOP_PERCENTS, gini


class GiniTests(unittest.TestCase):
    def test_equal_counts_give_zero_and_one_holder_gives_the_maximum(self):
        self.assertEqual(gini(np.array([5, 5, 5])), 0)
        # With n holders the largest attainable value is (n - 1) / n, not 1.
        self.assertAlmostEqual(gini(np.array([0, 0, 0, 4])), 0.75)

    def test_result_ignores_input_order_and_scale(self):
        values = np.array([1, 7, 2, 90, 3])
        self.assertAlmostEqual(gini(values), gini(np.sort(values)[::-1]))
        self.assertAlmostEqual(gini(values), gini(values * 1000))

    def test_result_grows_as_the_distribution_becomes_less_equal(self):
        progression = [gini(np.array(v)) for v in ([1, 1, 1, 1], [1, 1, 1, 5], [0, 0, 1, 5], [0, 0, 0, 4])]
        self.assertEqual(progression, sorted(progression))
        self.assertEqual(progression[0], 0)


class CutoffTests(unittest.TestCase):
    def test_the_cutoff_is_the_exact_ceiling_of_the_requested_share(self):
        # Fraction keeps this exact for any n; a float share can land just above
        # a whole number and take one content too many.
        self.assertEqual(math.ceil(Fraction('0.1') * 1000 / 100), 1)   # Exactly 1, not 2.
        for n in (1000, 1_877_981):
            for percent in TOP_PERCENTS:
                share = Fraction(percent) * n / 100
                k = math.ceil(share)
                self.assertTrue(k - 1 < share <= k, (percent, n))
                self.assertTrue(1 <= k <= n, (percent, n))

    def test_cutoffs_are_ordered_so_shares_can_only_grow(self):
        n = 1_877_981
        sizes = list(TOP_COUNTS) + [math.ceil(Fraction(p) * n / 100) for p in TOP_PERCENTS]
        self.assertEqual(sizes, sorted(sizes))
        self.assertEqual(sizes[-1], 187799)  # ceil(10% of 1,877,981)

    def test_the_target_share_index_stops_at_the_first_content_that_reaches_it(self):
        copies = np.array([5, 3, 1, 1])  # Ten copies in all; the first two reach exactly 80%.
        for target, expected in ((50, 1), (80, 2), (100, 4)):
            k = int(np.argmax(copies.cumsum() * 100 >= target * copies.sum())) + 1
            self.assertEqual(k, expected, target)

    def test_copies_exclude_each_contents_first_repository(self):
        repos = np.array([3, 1, 1])
        copies = repos - 1
        self.assertEqual(list(copies), [2, 0, 0])
        self.assertEqual(int(copies.sum()), int(repos.sum()) - len(repos))


if __name__ == '__main__':
    unittest.main()
