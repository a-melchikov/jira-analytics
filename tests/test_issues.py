from unittest import IsolatedAsyncioTestCase
from unittest.mock import patch

from jira_analytics.issues import load_project

CONFIG = {"jira": {"project": "TEST", "base_url": "https://example.org"}, "http": {}}


def issue(category, resolved):
    return {
        "fields": {
            "status": {"statusCategory": {"key": category}},
            "resolutiondate": resolved,
        }
    }


class ProjectIssuesTests(IsolatedAsyncioTestCase):
    async def test_only_completed_issues_with_resolution_date(self):
        done = issue("done", "2026-01-03")
        issues = [done, issue("done", None), issue("new", "2026-01-02")]
        histories = [{"key": "TEST-1", "changelog": {}}]
        with patch(
            "jira_analytics.issues.fetch_issues", side_effect=[issues, histories]
        ) as fetch:
            data = await load_project(CONFIG)

        self.assertEqual(data.all_issues, issues)
        self.assertEqual(data.completed, [done])
        self.assertEqual(data.histories, histories)
        first, second = fetch.await_args_list
        self.assertNotIn("expand", first.kwargs)
        self.assertEqual(second.kwargs["expand"], ["changelog"])

    async def test_history_timeout_preserves_other_reports(self):
        issues = [issue("done", "2026-01-03")]
        with (
            patch(
                "jira_analytics.issues.fetch_issues",
                side_effect=[issues, TimeoutError()],
            ),
            self.assertLogs("jira_analytics.issues", level="WARNING"),
        ):
            data = await load_project(CONFIG)

        self.assertEqual(data.all_issues, issues)
        self.assertEqual(data.completed, issues)
        self.assertEqual(data.histories, [])

    async def test_no_history_request_for_open_issues(self):
        issues = [issue("new", None)]
        with patch("jira_analytics.issues.fetch_issues", return_value=issues) as fetch:
            data = await load_project(CONFIG)

        fetch.assert_awaited_once()
        self.assertEqual(data.completed, [])
        self.assertEqual(data.histories, [])
