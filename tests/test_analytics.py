from collections import Counter
from datetime import date
from unittest import TestCase
from unittest.mock import patch

from jira_analytics.histograms import group_by_intervals
from jira_analytics.reports.daily import DailyReport
from jira_analytics.reports.lifetime import LifetimeReport
from jira_analytics.reports.priorities import PriorityReport
from jira_analytics.reports.statuses import StatusReport
from jira_analytics.reports.time_spent import TimeSpentReport
from jira_analytics.reports.users import UsersReport


class ReportTests(TestCase):
    def test_skip_empty_selection(self):
        report = LifetimeReport()
        with patch.object(report, "calculate") as calculate:
            report.build([])
        calculate.assert_not_called()

    def test_build_histogram(self):
        report = PriorityReport()
        with patch("jira_analytics.reports.base.plot_histogram") as plot:
            report.build([{"fields": {"priority": {"name": "Major"}}}])
        plot.assert_called_once_with(
            {"Major": 1}, title=report.title, xlabel=report.xlabel
        )

    def test_skip_empty_histogram(self):
        with patch("jira_analytics.reports.base.plot_histogram") as plot:
            TimeSpentReport().build([{"fields": {"timespent": None}}])
        plot.assert_not_called()


class LifetimeTests(TestCase):
    def test_full_days(self):
        issue = {
            "fields": {
                "created": "2026-01-01T10:00:00+0300",
                "resolutiondate": "2026-01-03T06:00:00+0000",
            }
        }
        self.assertEqual(
            LifetimeReport().calculate([issue]), group_by_intervals(Counter({1: 1}))
        )

    def test_interval_boundaries(self):
        result = group_by_intervals(Counter([6, 7, 14, 15, 365, 366]))
        self.assertEqual(result["6"], 1)
        self.assertEqual(result["7–14"], 2)
        self.assertEqual(result["15–30"], 1)
        self.assertEqual(result["181–365"], 1)
        self.assertEqual(result["366+"], 1)
        self.assertEqual(sum(result.values()), 6)

    def test_empty_selection(self):
        self.assertEqual(LifetimeReport().calculate([]), group_by_intervals(Counter()))

    def test_missing_dates(self):
        with self.assertRaisesRegex(ValueError, "TEST-1"):
            LifetimeReport().calculate([{"key": "TEST-1", "fields": {}}])

    def test_resolution_before_creation(self):
        issue = {"fields": {"created": "2026-01-02", "resolutiondate": "2026-01-01"}}
        with self.assertRaises(ValueError):
            LifetimeReport().calculate([issue])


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
            StatusReport().calculate([issue]),
            {
                "Open": group_by_intervals(Counter({1: 1})),
                "In Progress": group_by_intervals(Counter({1: 1})),
            },
        )

    def test_multiple_issues_and_late_changes(self):
        first = status_issue(
            ("2026-01-03T00:00", "Open", "Resolved"),
            ("2026-01-04T00:00", "Resolved", "Closed"),
        )
        second = status_issue(("2026-01-01T05:00", "Open", "In Progress"))
        self.assertEqual(
            StatusReport().calculate([first, second]),
            {
                "Open": group_by_intervals(Counter({2: 1, 0: 1})),
                "In Progress": group_by_intervals(Counter({1: 1})),
            },
        )

    def test_skip_unreliable_histories(self):
        truncated = status_issue(("2026-01-02", "Open", "Resolved"))
        truncated["changelog"]["total"] = 2
        broken = status_issue(
            ("2026-01-02", "Open", "In Progress"),
            ("2026-01-03", "Reopened", "Resolved"),
        )
        with self.assertLogs(
            "jira_analytics.reports.statuses", level="WARNING"
        ) as logs:
            result = StatusReport().calculate([truncated, broken, status_issue()])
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
        stats = DailyReport().calculate(issues)
        self.assertEqual(stats.dates, [date(2026, 1, i) for i in range(1, 5)])
        self.assertEqual(stats.created, [2, 0, 1, 0])
        self.assertEqual(stats.resolved, [0, 0, 1, 1])
        self.assertEqual(stats.total_created, [2, 2, 3, 3])
        self.assertEqual(stats.total_resolved, [0, 0, 1, 2])

    def test_unresolved_issue_near_midnight(self):
        issue = {
            "fields": {"created": "2026-01-01T01:00+03:00", "resolutiondate": None}
        }
        stats = DailyReport().calculate([issue])
        self.assertEqual(stats.dates, [date(2025, 12, 31)])
        self.assertEqual(stats.total_created, [1])
        self.assertEqual(stats.total_resolved, [0])

    def test_empty_project(self):
        self.assertEqual(DailyReport().calculate([]).dates, [])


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
        self.assertEqual(UsersReport().calculate(issues), [("Анна", 3), ("Борис", 1)])

    def test_distinct_accounts_with_same_name(self):
        issues = [
            {"fields": {"assignee": {"key": key, "displayName": "Иван", "name": login}}}
            for key, login in [("1", "ivan1"), ("2", "ivan2")]
        ]
        self.assertEqual(
            UsersReport().calculate(issues), [("Иван (ivan1)", 1), ("Иван (ivan2)", 1)]
        )

    def test_select_top_30(self):
        issues = [
            {"fields": {"reporter": {"key": str(i), "displayName": str(i)}}}
            for i in range(31)
        ]
        top = UsersReport().calculate(issues + [issues[-1]])
        self.assertEqual(len(top), 30)
        self.assertEqual(top[0], ("30", 2))

    def test_no_participants(self):
        self.assertEqual(UsersReport().calculate([{"fields": {}}]), [])


class TimeSpentTests(TestCase):
    def test_group_by_exact_duration(self):
        issues = [
            {"fields": {"timespent": s}} for s in (10800, 120, 9000, 10800, 172800)
        ]
        self.assertEqual(
            list(TimeSpentReport().calculate(issues).items()),
            [("2 мин", 1), ("2 ч 30 мин", 1), ("3 ч", 2), ("48 ч", 1)],
        )

    def test_no_logged_time(self):
        issues = [
            {"fields": fields} for fields in ({}, {"timespent": None}, {"timespent": 0})
        ]
        self.assertEqual(TimeSpentReport().calculate(issues), {})


class PriorityTests(TestCase):
    def test_priority_order_and_counts(self):
        issues = [
            {"fields": {"priority": {"name": name}}}
            for name in ("Minor", "Major", "Blocker", "Major", "Critical", "Trivial")
        ]
        counts = PriorityReport().calculate(issues)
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
            list(PriorityReport().calculate(issues).items()),
            [("High", 1), ("Не указан", 2)],
        )

    def test_empty_project(self):
        self.assertEqual(PriorityReport().calculate([]), {})
