import logging
from collections import Counter, defaultdict
from datetime import datetime, timedelta
from typing import Any

import matplotlib.pyplot as plt

from jira_analytics.histograms import draw_bars, group_by_intervals
from jira_analytics.issues import Issue
from jira_analytics.reports.base import Report

logger = logging.getLogger(__name__)


def _get_status_changes(
    histories: list[dict[str, Any]],
) -> list[tuple[datetime, str, str]]:
    changes = []
    for history in histories:
        for item in history["items"]:
            if item["field"] == "status":
                changed = datetime.fromisoformat(history["created"])
                changes.append((changed, item["fromString"], item["toString"]))
    return sorted(changes, key=lambda change: change[0])


def _status_durations(issue: Issue) -> dict[str, timedelta]:
    fields = issue["fields"]
    start = datetime.fromisoformat(fields["created"])
    resolved = datetime.fromisoformat(fields["resolutiondate"])
    changelog = issue.get("changelog")
    if not changelog or resolved < start:
        return {}
    histories = changelog["histories"]
    if changelog.get("startAt", 0) or len(histories) != changelog["total"]:
        return {}

    changes = _get_status_changes(histories)
    if not changes:
        return {}

    durations: dict[str, timedelta] = defaultdict(timedelta)
    status = changes[0][1]
    for changed, previous, current in changes:
        if previous != status or changed < start or not previous or not current:
            return {}
        end = min(changed, resolved)
        durations[status] += end - start
        if end == resolved:
            break
        start, status = changed, current
    else:
        durations[status] += resolved - start
    return durations


class StatusReport(Report[dict[str, dict[str, int]]]):
    def calculate(self, issues: list[Issue]) -> dict[str, dict[str, int]]:
        """Суммирует время задачи в каждом статусе."""
        distribution: dict[str, Counter[int]] = defaultdict(Counter)
        skipped = 0
        for issue in issues:
            durations = _status_durations(issue)
            if not durations:
                skipped += 1
                continue
            for status, duration in durations.items():
                distribution[status][duration.days] += 1

        if skipped:
            logger.warning(
                "Пропущено задач с неполной или противоречивой историей статусов: %d",
                skipped,
            )
        return {
            name: group_by_intervals(values) for name, values in distribution.items()
        }

    def plot(self, data: dict[str, dict[str, int]]) -> None:
        """Размещает гистограммы статусов в двух столбцах одного окна."""
        if not data:
            return

        for name, values in data.items():
            print(f"{name}:", values)

        rows = (len(data) + 1) // 2
        fig, axes = plt.subplots(
            rows, 2, figsize=(13, 3 * rows), squeeze=False, layout="constrained"
        )
        fig.suptitle("Распределение задач по времени в статусах", fontsize=15)
        for ax, (status, counts) in zip(axes.flat, sorted(data.items())):
            draw_bars(ax, counts, fontsize=8, margin=0.15)
            ax.set_title(status)
            ax.tick_params(axis="x", labelsize=8, labelrotation=25)

        if len(data) % 2:
            axes[-1, -1].remove()
        fig.supxlabel("Время в статусе, полные дни")
        fig.supylabel("Количество задач")
