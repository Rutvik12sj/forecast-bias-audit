import unittest

from forecast_bias_audit.metrics import (
    bias_percent,
    compute_metrics,
    mape,
    tracking_signal,
    wape,
)


class TestMetrics(unittest.TestCase):
    def test_wape_uses_total_actual_as_denominator(self):
        pairs = [(110, 100), (90, 100)]
        self.assertAlmostEqual(wape(pairs), 0.10)

    def test_wape_is_none_when_total_actual_is_zero(self):
        self.assertIsNone(wape([(10, 0), (5, 0)]))

    def test_mape_excludes_zero_actual_periods(self):
        value, used, excluded = mape([(110, 100), (40, 0), (90, 100)])
        self.assertAlmostEqual(value, 0.10)
        self.assertEqual(used, 2)
        self.assertEqual(excluded, 1)

    def test_mape_is_none_when_every_actual_is_zero(self):
        value, used, excluded = mape([(10, 0), (5, 0)])
        self.assertIsNone(value)
        self.assertEqual(used, 0)
        self.assertEqual(excluded, 2)

    def test_bias_percent_is_signed(self):
        self.assertAlmostEqual(bias_percent([(120, 100), (110, 100)]), 15.0)
        self.assertAlmostEqual(bias_percent([(80, 100), (90, 100)]), -15.0)

    def test_mean_error_keeps_direction(self):
        metrics = compute_metrics([(130, 100), (120, 100)])
        self.assertAlmostEqual(metrics.mean_error, 25.0)
        self.assertAlmostEqual(metrics.total_error, 50.0)

    def test_tracking_signal_drifts_with_consistent_bias(self):
        pairs = [(130, 100)] * 6
        self.assertAlmostEqual(tracking_signal(pairs), 6.0)

    def test_tracking_signal_near_zero_when_errors_cancel(self):
        pairs = [(110, 100), (90, 100), (110, 100), (90, 100)]
        self.assertAlmostEqual(tracking_signal(pairs), 0.0)

    def test_over_under_exact_counts(self):
        metrics = compute_metrics([(110, 100), (90, 100), (100, 100)])
        self.assertEqual(metrics.over_periods, 1)
        self.assertEqual(metrics.under_periods, 1)
        self.assertEqual(metrics.exact_periods, 1)

    def test_empty_input(self):
        metrics = compute_metrics([])
        self.assertEqual(metrics.periods, 0)
        self.assertIsNone(metrics.wape)
        self.assertIsNone(metrics.mape)
        self.assertIsNone(metrics.mean_error)


if __name__ == "__main__":
    unittest.main()
