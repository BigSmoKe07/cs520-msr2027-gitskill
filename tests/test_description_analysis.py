"""Small fixtures for measurement edge cases; full-data checks live in the script."""

import unittest

from scripts.analyze_descriptions import features


class DescriptionFeaturesTest(unittest.TestCase):
    def test_missing_text_is_not_zero_length_measurement(self):
        for text in (None, '', ' \n\t '):
            self.assertEqual(features(text), (False, None, None, None, None, False, None))

    def test_formula_with_simple_monosyllabic_sentences(self):
        result = features('The cat sat. The dog ran.')
        self.assertEqual(result[1:4], (25, 6, 2))
        expected = 206.835 - 1.015 * (6 / 2) - 84.6 * (6 / 6)
        self.assertAlmostEqual(result[-1], expected)
        self.assertGreater(result[-1], 100)  # Keep raw scores rather than clipping.

    def test_short_and_non_latin_descriptions_have_no_score(self):
        for text in ('one word', '这是中文。这里还有中文。这是第三句。'):
            self.assertFalse(features(text)[-2])
            self.assertIsNone(features(text)[-1])

    def test_outer_whitespace_does_not_change_counts(self):
        self.assertEqual(features('cat dog mouse'), features('  cat dog mouse\n'))

    def test_hyphenated_terms_count_as_separate_words(self):
        self.assertEqual(features('test-description with scripts')[2], 4)


if __name__ == '__main__':
    unittest.main()
