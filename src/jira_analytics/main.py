import logging
from collections import Counter
from datetime import datetime
from typing import Any

import matplotlib.pyplot as plt
import requests

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)

logger = logging.getLogger(__name__)


def main() -> None:
    url: str = "https://issues.apache.org/jira/rest/api/2/search"

    headers: dict[str, str] = {"Accept": "application/json"}

    payload: dict[str, Any] = {
        "fields": ["created", "resolutiondate"],
        "jql": (
            "project = KAFKA "
            "AND statusCategory = Done "
            "AND resolutiondate IS NOT EMPTY "
            "ORDER BY key ASC"
        ),
        "maxResults": 100,
        "startAt": 0,
    }

    durations: Counter[int] = Counter()

    logger.info("Начало получения задач")

    with requests.Session() as session:
        while True:
            response = session.post(url, json=payload, headers=headers, timeout=30)
            response.raise_for_status()

            data = response.json()
            issues = data["issues"]

            if not issues:
                break

            for issue in issues:
                fields = issue["fields"]

                created: datetime = datetime.fromisoformat(fields["created"])
                resolved: datetime = datetime.fromisoformat(fields["resolutiondate"])

                days: int = (resolved - created).days
                durations[days] += 1

            payload["startAt"] += len(issues)

            logger.info(
                "Обработано задач: %d/%d",
                payload["startAt"],
                data["total"],
            )

            if payload["startAt"] >= data["total"]:
                break

    intervals: dict[str, tuple[int, int | None]] = {
        "0": (0, 0),
        "1": (1, 1),
        "2": (2, 2),
        "3": (3, 3),
        "4": (4, 4),
        "5": (5, 5),
        "6": (6, 6),
        "7–14": (7, 14),
        "15–30": (15, 30),
        "31–90": (31, 90),
        "91–180": (91, 180),
        "181–365": (181, 365),
        "366+": (366, None),
    }

    result: dict[str, int] = {}

    for label, (lower, upper) in intervals.items():
        result[label] = sum(
            count
            for days, count in durations.items()
            if days >= lower and (upper is None or days <= upper)
        )

    logger.info("Обработка завершена. Всего задач: %d", sum(result.values()))

    print(result)

    plt.figure(figsize=(12, 6))

    bars = plt.bar(
        list(result.keys()),
        list(result.values()),
        width=0.85,
    )

    plt.bar_label(bars, padding=3, fontsize=9)
    plt.margins(y=0.1)

    plt.title("Распределение задач по времени жизни")
    plt.xlabel("Время жизни задачи, полные дни")
    plt.ylabel("Количество задач")

    plt.gca().set_axisbelow(True)
    plt.grid(axis="y", alpha=0.3)

    plt.tight_layout()
    plt.show()


if __name__ == "__main__":
    main()
