"""Focused checks for the modelling helpers; full-data checks live in the script."""

import unittest

import numpy as np
import pandas as pd
import statsmodels.api as sm

from scripts.model_reuse import (REFERENCE_LANGUAGE, build_design, coefficient_rows,
                                 profile_alpha, standardize)


def negative_binomial_sample(mu, alpha, size, seed):
    """NB2 draw: mean mu, variance mu + alpha * mu ** 2."""
    size_parameter = 1 / alpha
    return np.random.default_rng(seed).negative_binomial(
        size_parameter, size_parameter / (size_parameter + mu), size)


class StandardizeTests(unittest.TestCase):
    def test_log1p_then_z_score(self):
        values, centre, spread = standardize(np.array([0, 1, 10, 100, 1000]))
        self.assertAlmostEqual(float(values.mean()), 0)
        self.assertAlmostEqual(float(values.std(ddof=0)), 1)
        self.assertAlmostEqual(centre, float(np.log1p([0, 1, 10, 100, 1000]).mean()))
        self.assertGreater(spread, 0)

    def test_zero_is_a_real_value_not_a_gap(self):
        values, _, _ = standardize(np.array([0, 0, 1, 3]))
        self.assertEqual(values[0], values[1])
        self.assertLess(values[0], values[2])

    def test_constant_predictor_is_rejected(self):
        with self.assertRaises(ValueError):
            standardize(np.array([7, 7, 7]))


class DesignTests(unittest.TestCase):
    def frame(self, languages):
        size = len(languages)
        return pd.DataFrame({'description_words': np.arange(size) + 1,
                             'body_chars': np.arange(size) * 10 + 5,
                             'median_stars': np.arange(size) % 7,
                             'median_repo_age_days': np.arange(size) * 3 + 1,
                             'has_scripts': (np.arange(size) // 3) % 2,
                             'has_references': (np.arange(size) // 2) % 2,
                             'modal_language': languages})

    def test_reference_language_has_no_column_and_rare_ones_collapse(self):
        languages = [REFERENCE_LANGUAGE] * 6 + ['Rust'] * 4 + ['Erlang'] * 2
        design, terms, _ = build_design(self.frame(languages), set(), [REFERENCE_LANGUAGE, 'Rust'])
        self.assertNotIn(f'language_{REFERENCE_LANGUAGE}', terms)
        self.assertIn('language_Rust', terms)
        self.assertIn('language_other', terms)
        self.assertNotIn('language_Erlang', terms)
        # Erlang rows, and only those, land in 'other'.
        self.assertEqual(design[:, terms.index('language_other')].sum(), 2)
        self.assertEqual(design.shape, (12, len(terms)))

    def test_readability_term_only_when_the_column_is_offered(self):
        frame = self.frame([REFERENCE_LANGUAGE, 'Rust', REFERENCE_LANGUAGE, 'Erlang'] * 4)
        frame['flesch_reading_ease'] = np.linspace(10, 90, len(frame))
        _, without, _ = build_design(frame, set(), [REFERENCE_LANGUAGE, 'Rust'])
        _, with_term, scaling = build_design(frame, {'flesch_reading_ease'},
                                             [REFERENCE_LANGUAGE, 'Rust'])
        self.assertNotIn('flesch_reading_ease_sd', without)
        self.assertIn('flesch_reading_ease_sd', with_term)
        self.assertIn('flesch_reading_ease_sd', scaling)

    def test_intercept_is_first_and_the_matrix_is_full_rank(self):
        design, terms, _ = build_design(self.frame([REFERENCE_LANGUAGE, 'Rust', 'Erlang'] * 4), set(),
                                        [REFERENCE_LANGUAGE, 'Rust'])
        self.assertEqual(terms[0], 'intercept')
        self.assertTrue((design[:, 0] == 1).all())
        self.assertEqual(np.linalg.matrix_rank(design), design.shape[1])


class DispersionTests(unittest.TestCase):
    def test_profile_recovers_a_known_dispersion(self):
        size, alpha = 20_000, 4.0
        x = np.random.default_rng(1).normal(size=size)
        mu = np.exp(.5 + .3 * x)
        y = np.array([negative_binomial_sample(m, alpha, 1, seed)[0]
                      for seed, m in enumerate(mu)], dtype=float)
        estimated, profile = profile_alpha(y, sm.add_constant(x[:, None]), bracket=(.5, 40.))
        self.assertAlmostEqual(estimated, alpha, delta=.6)
        self.assertEqual(max(profile, key=lambda r: r['log_likelihood'])['alpha'], estimated)

    def test_bracket_that_excludes_the_optimum_is_rejected(self):
        y = negative_binomial_sample(2.0, 5.0, 5_000, 7).astype(float)
        with self.assertRaises(ValueError):
            profile_alpha(y, np.ones((5_000, 1)), bracket=(.01, .05))


class CoefficientTests(unittest.TestCase):
    def test_irr_is_the_exponentiated_coefficient_inside_its_interval(self):
        x = np.random.default_rng(3).normal(size=4_000)
        y = negative_binomial_sample(1.5, 2.0, 4_000, 4).astype(float)
        model = sm.GLM(y, sm.add_constant(x[:, None]),
                       family=sm.families.NegativeBinomial(alpha=2.)).fit()
        reported = coefficient_rows(model, ['intercept', 'x'], 'test', 2., len(y))
        self.assertEqual([r['term'] for r in reported], ['intercept', 'x'])
        for row in reported:
            self.assertAlmostEqual(row['incidence_rate_ratio'], np.exp(row['coefficient']))
            self.assertLess(row['irr_lower_95'], row['incidence_rate_ratio'])
            self.assertGreater(row['irr_upper_95'], row['incidence_rate_ratio'])
            self.assertEqual(row['n_observations'], len(y))


if __name__ == '__main__':
    unittest.main()
