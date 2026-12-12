from collections import Counter
from datetime import date
from unittest import TestCase

from jira_analytics.analytics import (
    calculate_daily_statistics,
    calculate_lifetime_distribution,
    calculate_priority_distribution,
    calculate_status_distribution,
    calculate_time_spent_distribution,
    calculate_top_users,
    group_by_intervals,
)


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


def status_issue(*changes):
    return {
        "fields": {"created": "2026-01-01T00:00", "resolutiondate": "2026-01-03T00:00"},
        "changelog": {
            "total": len(changes),
            "histories": [
                {
                    "created": at,
                    "items": [
                        {"field": "status", "fromString": previous, "toString": current}
                    ],
                }
                for at, previous, current in changes
            ],
        },
    }


class StatusTests(TestCase):
    def test_sum_before_rounding(self):
        issue = status_issue(
            ("2026-01-03T00:00:00.028", "Open", "Resolved"),
            ("2026-01-01T12:00", "Open", "In Progress"),
            ("2026-01-02T12:00", "In Progress", "Open"),
        )
        issue["changelog"]["histories"][0]["items"].append({"field": "priority"})
        self.assertEqual(
            calculate_status_distribution([issue]),
            {"Open": Counter({1: 1}), "In Progress": Counter({1: 1})},
        )

    def test_multiple_issues_and_late_changes(self):
        first = status_issue(
            ("2026-01-03T00:00", "Open", "Resolved"),
            ("2026-01-04T00:00", "Resolved", "Closed"),
        )
        second = status_issue(("2026-01-01T05:00", "Open", "In Progress"))
        self.assertEqual(
            calculate_status_distribution([first, second]),
            {"Open": Counter({2: 1, 0: 1}), "In Progress": Counter({1: 1})},
        )

    def test_skip_unreliable_histories(self):
        truncated = status_issue(("2026-01-02", "Open", "Resolved"))
        truncated["changelog"]["total"] = 2
        broken = status_issue(
            ("2026-01-02", "Open", "In Progress"),
            ("2026-01-03", "Reopened", "Resolved"),
        )
        with self.assertLogs("jira_analytics.analytics", level="WARNING") as logs:
            result = calculate_status_distribution([truncated, broken, status_issue()])
        self.assertEqual(result, {})
        self.assertIn("3", logs.output[0])


class DailyStatisticsTests(TestCase):
    def test_calendar_gaps_and_totals(self):
        issues = [
            {
                "fields": {
                    "created": "2026-01-03T00:00Z",
                    "resolutiondate": "2026-01-03T00:00Z",
                }
            },
            {"fields": {"created": "2026-01-01T00:00Z", "resolutiondate": None}},
            {
                "fields": {
                    "created": "2026-01-01T00:00Z",
                    "resolutiondate": "2026-01-04T00:00Z",
                }
            },
        ]
        stats = calculate_daily_statistics(issues)
        self.assertEqual(stats.dates, [date(2026, 1, i) for i in range(1, 5)])
        self.assertEqual(stats.created, [2, 0, 1, 0])
        self.assertEqual(stats.resolved, [0, 0, 1, 1])
        self.assertEqual(stats.total_created, [2, 2, 3, 3])
        self.assertEqual(stats.total_resolved, [0, 0, 1, 2])

    def test_unresolved_issue_near_midnight(self):
        issue = {
            "fields": {"created": "2026-01-01T01:00+03:00", "resolutiondate": None}
        }
        stats = calculate_daily_statistics([issue])
        self.assertEqual(stats.dates, [date(2025, 12, 31)])
        self.assertEqual(stats.total_created, [1])
        self.assertEqual(stats.total_resolved, [0])

    def test_empty_project(self):
        self.assertEqual(calculate_daily_statistics([]).dates, [])


class TopUsersTests(TestCase):
    def test_count_each_participant_once_per_issue(self):
        alice = {"key": "a", "displayName": "Анна"}
        bob = {"key": "b", "displayName": "Борис"}
        issues = [
            {"fields": {"assignee": alice, "reporter": alice}},
            {"fields": {"assignee": bob, "reporter": alice}},
            {"fields": {"assignee": None, "reporter": alice}},
            {"fields": {"assignee": None, "reporter": None}},
        ]
        self.assertEqual(calculate_top_users(issues), [("Анна", 3), ("Борис", 1)])

    def test_distinct_accounts_with_same_name(self):
        issues = [
            {"fields": {"assignee": {"key": key, "displayName": "Иван", "name": login}}}
            for key, login in [("1", "ivan1"), ("2", "ivan2")]
        ]
        self.assertEqual(
            calculate_top_users(issues), [("Иван (ivan1)", 1), ("Иван (ivan2)", 1)]
        )

    def test_select_top_30(self):
        issues = [
            {"fields": {"reporter": {"key": str(i), "displayName": str(i)}}}
            for i in range(31)
        ]
        top = calculate_top_users(issues + [issues[-1]])
        self.assertEqual(len(top), 30)
        self.assertEqual(top[0], ("30", 2))

    def test_no_participants(self):
        self.assertEqual(calculate_top_users([{"fields": {}}]), [])


class TimeSpentTests(TestCase):
    def test_group_by_exact_duration(self):
        issues = [
            {"fields": {"timespent": s}} for s in (10800, 120, 9000, 10800, 172800)
        ]
        self.assertEqual(
            calculate_time_spent_distribution(issues),
            Counter({120: 1, 9000: 1, 10800: 2, 172800: 1}),
        )

    def test_no_logged_time(self):
        issues = [
            {"fields": fields} for fields in ({}, {"timespent": None}, {"timespent": 0})
        ]
        self.assertEqual(calculate_time_spent_distribution(issues), Counter())


class PriorityTests(TestCase):
    def test_priority_order_and_counts(self):
        issues = [
            {"fields": {"priority": {"name": name}}}
            for name in ("Minor", "Major", "Blocker", "Major", "Critical", "Trivial")
        ]
        counts = calculate_priority_distribution(issues)
        self.assertEqual(
            list(counts), ["Blocker", "Critical", "Major", "Minor", "Trivial"]
        )
        self.assertEqual(counts["Major"], 2)
        self.assertEqual(sum(counts.values()), len(issues))

    def test_missing_and_custom_priorities(self):
        issues = [
            {"fields": {"priority": None}},
            {"fields": {"priority": {"name": "High"}}},
            {"fields": {}},
        ]
        self.assertEqual(
            list(calculate_priority_distribution(issues).items()),
            [("High", 1), ("Не указан", 2)],
        )

    def test_empty_project(self):
        self.assertEqual(calculate_priority_distribution([]), {})
