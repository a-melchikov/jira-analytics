import logging
from collections import Counter

from jira_analytics.issues import Issue
from jira_analytics.reports.base import HistogramReport

logger = logging.getLogger(__name__)


def format_time_spent(seconds: int) -> str:
    """Форматирует трудозатраты."""
    hours, remainder = divmod(seconds, 3600)
    minutes, seconds = divmod(remainder, 60)
    parts = [(hours, "ч"), (minutes, "мин"), (seconds, "с")]
    return " ".join(f"{value} {unit}" for value, unit in parts if value) or "0 с"


class TimeSpentReport(HistogramReport):
    title = "Распределение завершённых задач по трудозатратам"
    xlabel = "Зарегистрированное время на задачу"

    def calculate(self, issues: list[Issue]) -> dict[str, int]:
        """Группирует завершённые задачи по зарегистрированному времени."""
        counts = Counter()
        for issue in issues:
            seconds = issue["fields"].get("timespent")
            if seconds is not None and seconds > 0:
                counts[seconds] += 1
        if not counts:
            logger.info("Нет завершённых задач с зарегистрированными трудозатратами")
            return {}

        logger.info(
            "Задач с зарегистрированными трудозатратами: %d из %d",
            counts.total(),
            len(issues),
        )
        return {format_time_spent(seconds): n for seconds, n in sorted(counts.items())}
