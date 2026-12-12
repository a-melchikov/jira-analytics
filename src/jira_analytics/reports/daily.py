import logging
from collections import Counter
from datetime import UTC, date, datetime, timedelta
from itertools import accumulate
from typing import NamedTuple

import matplotlib.pyplot as plt
from matplotlib.ticker import MaxNLocator

from jira_analytics.issues import Issue, issue_dates
from jira_analytics.reports.base import Report

logger = logging.getLogger(__name__)


def _utc_day(timestamp: datetime) -> date:
    return timestamp.astimezone(UTC).date() if timestamp.tzinfo else timestamp.date()


class DailyStatistics(NamedTuple):
    dates: list[date]
    created: list[int]
    resolved: list[int]
    total_created: list[int]
    total_resolved: list[int]


class DailyReport(Report[DailyStatistics]):
    def calculate(self, issues: list[Issue]) -> DailyStatistics:
        """Считает созданные и решённые задачи по дням."""
        created = Counter()
        resolved = Counter()
        for issue in issues:
            opened, closed = issue_dates(issue)
            created[_utc_day(opened)] += 1
            if closed is not None:
                resolved[_utc_day(closed)] += 1

        if not created:
            return DailyStatistics([], [], [], [], [])

        start = min(created)
        end = max(created.keys() | resolved.keys())
        dates = [start + timedelta(days=i) for i in range((end - start).days + 1)]
        created_counts = [created[day] for day in dates]
        closed_counts = [resolved[day] for day in dates]
        return DailyStatistics(
            dates,
            created_counts,
            closed_counts,
            list(accumulate(created_counts)),
            list(accumulate(closed_counts)),
        )

    def plot(self, data: DailyStatistics) -> None:
        """Показывает дневные значения и накопительные итоги."""
        if not data.dates:
            return

        logger.info(
            "Всего создано: %d, закрыто: %d",
            data.total_created[-1],
            data.total_resolved[-1],
        )
        fig, (daily, cumulative) = plt.subplots(
            2, 1, sharex=True, figsize=(13, 8), layout="constrained"
        )
        fig.suptitle("Созданные и закрытые задачи", fontsize=15)
        marker = "o" if len(data.dates) < 30 else None
        for ax, title, created, resolved in (
            (daily, "За день", data.created, data.resolved),
            (cumulative, "Накопительный итог", data.total_created, data.total_resolved),
        ):
            ax.plot(
                data.dates, created, label="Создано", color="#2171b5", marker=marker
            )
            ax.plot(
                data.dates, resolved, label="Закрыто", color="#d95f02", marker=marker
            )
            ax.set(title=title, ylabel="Количество задач", ylim=(0, None))
            ax.yaxis.set_major_locator(MaxNLocator(integer=True))
            ax.grid(alpha=0.25)
            ax.margins(x=0.01)

        daily.legend(loc="upper right", ncols=2)
        cumulative.legend(loc="upper left")
        if len(data.dates) < 10:
            cumulative.set_xticks(
                data.dates, [day.strftime("%d.%m.%Y") for day in data.dates]
            )
        cumulative.set_xlabel("Календарные дни (UTC)")
