from collections import Counter

from jira_analytics.histograms import group_by_intervals
from jira_analytics.issues import Issue, issue_dates
from jira_analytics.reports.base import HistogramReport


class LifetimeReport(HistogramReport):
    title = "Распределение задач по времени жизни"
    xlabel = "Время жизни задачи, полные дни"

    def calculate(self, issues: list[Issue]) -> dict[str, int]:
        """Группирует задачи по числу полных суток от создания до решения."""
        durations = Counter()
        for issue in issues:
            created, resolved = issue_dates(issue)
            if resolved is None:
                raise ValueError(
                    f"Задача {issue.get('key', '?')}: отсутствует resolutiondate"
                )
            durations[(resolved - created).days] += 1
        return group_by_intervals(durations)

    def plot(self, data: dict[str, int]) -> None:
        print("Время жизни:", data)
        super().plot(data)
