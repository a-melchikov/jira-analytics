from collections import Counter

from jira_analytics.issues import Issue
from jira_analytics.reports.base import HistogramReport


class PriorityReport(HistogramReport):
    title = "Распределение задач по приоритетам"
    xlabel = "Приоритет (Priority)"

    def calculate(self, issues: list[Issue]) -> dict[str, int]:
        """Считает задачи по приоритетам."""
        counts = Counter()
        for issue in issues:
            priority = issue["fields"].get("priority") or {}
            counts[priority.get("name") or "Не указан"] += 1

        order = ("Blocker", "Critical", "Major", "Minor", "Trivial")
        result = {name: counts.pop(name) for name in order if name in counts}
        missing = counts.pop("Не указан", 0)
        result.update(sorted(counts.items()))
        if missing:
            result["Не указан"] = missing
        return result
