import logging
from collections import Counter, defaultdict
from datetime import UTC, date, datetime, timedelta
from itertools import accumulate
from math import inf
from typing import Any, NamedTuple

logger = logging.getLogger(__name__)

INTERVALS = {
    **{str(day): (day, day) for day in range(7)},
    "7–14": (7, 14),
    "15–30": (15, 30),
    "31–90": (31, 90),
    "91–180": (91, 180),
    "181–365": (181, 365),
    "366+": (366, inf),
}


def calculate_lifetime_distribution(issues: list[dict[str, Any]]) -> Counter[int]:
    """Считает задачи по числу полных суток от создания до решения."""
    durations: Counter[int] = Counter()
    for issue in issues:
        try:
            fields = issue["fields"]
            created = datetime.fromisoformat(fields["created"])
            resolved = datetime.fromisoformat(fields["resolutiondate"])
            days = (resolved - created).days
        except (KeyError, TypeError, ValueError, OverflowError) as error:
            raise ValueError(
                f"Задача {issue.get('key', '?')}: проверьте created и resolutiondate"
            ) from error
        if days < 0:
            raise ValueError(f"Задача {issue.get('key', '?')}: решение раньше создания")
        durations[days] += 1
    return durations


def _status_durations(issue: dict[str, Any]) -> dict[str, timedelta]:
    fields = issue["fields"]
    start = datetime.fromisoformat(fields["created"])
    resolved = datetime.fromisoformat(fields["resolutiondate"])
    changelog = issue.get("changelog")
    if not changelog or resolved < start:
        return {}
    histories = changelog["histories"]
    if changelog.get("startAt", 0) or len(histories) != changelog["total"]:
        return {}

    changes = [
        (
            datetime.fromisoformat(history["created"]),
            item["fromString"],
            item["toString"],
        )
        for history in histories
        for item in history["items"]
        if item["field"] == "status"
    ]
    if not changes:
        return {}

    changes.sort(key=lambda change: change[0])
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


def calculate_status_distribution(
    issues: list[dict[str, Any]],
) -> dict[str, Counter[int]]:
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
    return dict(distribution)


def group_by_intervals(durations: Counter[int]) -> dict[str, int]:
    """Объединяет значения по интервалам с включёнными границами."""
    return {
        label: sum(count for days, count in durations.items() if lower <= days <= upper)
        for label, (lower, upper) in INTERVALS.items()
    }


class DailyStatistics(NamedTuple):
    dates: list[date]
    created: list[int]
    resolved: list[int]
    total_created: list[int]
    total_resolved: list[int]


def calculate_daily_statistics(issues: list[dict[str, Any]]) -> DailyStatistics:
    """Считает создания и решения по календарным дням"""
    created = Counter()
    resolved = Counter()
    for issue in issues:
        fields = issue["fields"]
        opened = datetime.fromisoformat(fields["created"])
        created[opened.astimezone(UTC).date() if opened.tzinfo else opened.date()] += 1
        if fields["resolutiondate"]:
            closed = datetime.fromisoformat(fields["resolutiondate"])
            if closed < opened:
                raise ValueError(
                    f"Задача {issue.get('key', '?')}: решение раньше создания"
                )
            resolved[
                closed.astimezone(UTC).date() if closed.tzinfo else closed.date()
            ] += 1

    if not created:
        return DailyStatistics([], [], [], [], [])

    start = min(created)
    end = max(max(created), max(resolved, default=start))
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


def calculate_top_users(issues: list[dict[str, Any]]) -> list[tuple[str, int]]:
    """Считает задачу один раз для каждого исполнителя или автора."""
    counts = Counter()
    users = {}
    for issue in issues:
        fields = issue["fields"]
        participants = {
            user["key"]: user
            for user in (fields.get("assignee"), fields.get("reporter"))
            if user
        }
        users.update(participants)
        counts.update(participants.keys())

    top = counts.most_common(30)
    names = Counter(users[key]["displayName"] for key, _ in top)
    result = []
    for key, count in top:
        name = users[key]["displayName"]
        if names[name] > 1:
            name = f"{name} ({users[key].get('name') or key})"
        result.append((name, count))
    return result


def calculate_time_spent_distribution(issues: list[dict[str, Any]]) -> Counter[int]:
    """Группирует завершённые задачи по зарегистрированному времени в секундах."""
    counts = Counter()
    for issue in issues:
        seconds = issue["fields"].get("timespent")
        if seconds is not None and seconds > 0:
            counts[seconds] += 1
    return counts


def calculate_priority_distribution(issues: list[dict[str, Any]]) -> dict[str, int]:
    """Считает задачи по приоритетам, сохраняя нестандартные и пустые значения."""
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
