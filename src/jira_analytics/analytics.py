from collections import Counter
from datetime import datetime
from math import inf
from typing import Any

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


def group_by_intervals(durations: Counter[int]) -> dict[str, int]:
    """Объединяет значения по интервалам с включёнными границами."""
    return {
        label: sum(count for days, count in durations.items() if lower <= days <= upper)
        for label, (lower, upper) in INTERVALS.items()
    }
