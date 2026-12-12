from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch

from jira_analytics.main import main


class CliTests(TestCase):
    def test_select_reports_and_config(self):
        issues = [
            {
                "fields": {
                    "status": {"statusCategory": {"key": "done"}},
                    "resolutiondate": "2026-01-03",
                    "timespent": 60,
                }
            }
        ]
        with (
            patch(
                "jira_analytics.main.load_config",
                return_value={
                    "jira": {"project": "TEST", "base_url": "https://example.org"},
                    "http": {},
                },
            ) as load,
            patch("jira_analytics.issues.fetch_issues", return_value=issues) as fetch,
            patch("jira_analytics.reports.base.plot_histogram") as plot,
            patch("jira_analytics.main.plt.show"),
            self.assertLogs(level="INFO"),
        ):
            main(["--report", "6", "5", "6", "--config", "test.toml"])

        load.assert_called_once_with(Path("test.toml"))
        fetch.assert_awaited_once()
        self.assertNotIn("expand", fetch.await_args.kwargs)
        self.assertEqual(
            [call.args[0] for call in plot.call_args_list],
            [{"Не указан": 1}, {"1 мин": 1}],
        )

    def test_help_without_config(self):
        output = StringIO()
        with redirect_stdout(output), self.assertRaises(SystemExit) as result:
            main(["--config", "missing.toml", "--help"])
        self.assertEqual(result.exception.code, 0)
        self.assertIn("--report", output.getvalue())
        self.assertIn("--config", output.getvalue())

    def test_invalid_report(self):
        for args in (["--report"], ["--report", "0"], ["--report", "1", "7"]):
            with (
                self.subTest(args=args),
                redirect_stderr(StringIO()),
                self.assertRaises(SystemExit) as result,
            ):
                main(args)
            self.assertEqual(result.exception.code, 2)
