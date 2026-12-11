from collections import Counter
from unittest import TestCase

from jira_analytics.analytics import calculate_lifetime_distribution, group_by_intervals


class LifetimeTests(TestCase):
    def test_full_days(self):
        issue = {
            "fields": {
                "created": "2026-01-01T10:00:00+0300",
                "resolutiondate": "2026-01-03T06:00:00+0000",
            }
        }
        self.assertEqual(calculate_lifetime_distribution([issue]), Counter({1: 1}))

    def test_interval_boundaries(self):
        result = group_by_intervals(Counter([6, 7, 14, 15, 365, 366]))
        self.assertEqual(result["6"], 1)
        self.assertEqual(result["7–14"], 2)
        self.assertEqual(result["15–30"], 1)
        self.assertEqual(result["181–365"], 1)
        self.assertEqual(result["366+"], 1)
        self.assertEqual(sum(result.values()), 6)

    def test_empty_selection(self):
        self.assertEqual(calculate_lifetime_distribution([]), Counter())

    def test_missing_dates(self):
        with self.assertRaisesRegex(ValueError, "TEST-1"):
            calculate_lifetime_distribution([{"key": "TEST-1", "fields": {}}])

    def test_resolution_before_creation(self):
        issue = {"fields": {"created": "2026-01-02", "resolutiondate": "2026-01-01"}}
        with self.assertRaises(ValueError):
            calculate_lifetime_distribution([issue])
