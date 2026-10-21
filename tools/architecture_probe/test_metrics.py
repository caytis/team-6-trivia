"""Checks that the report cannot call a failed measurement successful."""
import unittest
from metrics import assess


class MeasurementTests(unittest.TestCase):
    def sample(self, **changes):
        sample = dict(latencies_ms=[100, 200, 900], errors=0,
                      expected=3, actual=3, duplicates=0,
                      scores_correct=True, peak_inflight=2, clients=2)
        sample.update(changes)
        return sample

    def test_valid_sample_passes(self):
        self.assertTrue(assess(self.sample())["passed"])

    def test_slow_request_fails_even_if_percentile_is_fast(self):
        self.assertFalse(assess(self.sample(latencies_ms=[100]*99+[1001], expected=100, actual=100))["passed"])

    def test_missing_record_fails(self):
        self.assertFalse(assess(self.sample(actual=2))["passed"])

    def test_request_error_fails(self):
        self.assertFalse(assess(self.sample(errors=1))["passed"])

    def test_sequential_run_cannot_claim_concurrency(self):
        self.assertFalse(assess(self.sample(peak_inflight=1))["passed"])

    def test_duplicate_or_bad_score_fails(self):
        self.assertFalse(assess(self.sample(duplicates=1))["passed"])
        self.assertFalse(assess(self.sample(scores_correct=False))["passed"])


if __name__ == "__main__":
    unittest.main()
