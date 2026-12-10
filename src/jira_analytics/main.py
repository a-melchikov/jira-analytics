import asyncio
import logging
from collections import Counter
from datetime import datetime
from typing import Any

import aiohttp
import matplotlib.pyplot as plt

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)

logger = logging.getLogger(__name__)


async def fetch_issues() -> list[dict[str, Any]]:
    """Получает все завершённые задачи проекта Kafka."""
    url = "https://issues.apache.org/jira/rest/api/2/search"

    payload: dict[str, Any] = {
        "fields": ["created", "resolutiondate"],
        "jql": (
            "project = KAFKA "
            "AND statusCategory = Done "
            "AND resolutiondate IS NOT EMPTY "
            "ORDER BY key ASC"
        ),
        "maxResults": 500,
    }

    concurrency = 4

    logger.info("Начало получения задач")

    async with aiohttp.ClientSession(
        headers={"Accept": "application/json"},
        timeout=aiohttp.ClientTimeout(total=30),
        raise_for_status=True,
    ) as session:

        async def fetch_page(start_at: int) -> dict[str, Any]:
            async with session.post(
                url,
                json={**payload, "startAt": start_at},
            ) as response:
                return await response.json()

        first_page = await fetch_page(0)

        total: int = first_page["total"]
        issues: list[dict[str, Any]] = first_page["issues"]
        page_size: int = len(issues)

        logger.info("Получено задач: %d/%d", len(issues), total)

        if total == 0:
            return issues

        if page_size == 0:
            raise RuntimeError("Получена пустая первая страница")

        for start_at in range(
            page_size, total, page_size * concurrency
        ):
            pages = await asyncio.gather(
                *(
                    fetch_page(offset)
                    for offset in range(
                        start_at,
                        min(start_at + page_size * concurrency, total),
                        page_size,
                    )
                )
            )

            for page in pages:
                issues.extend(page["issues"])

            logger.info("Получено задач: %d/%d", len(issues), total)

        if len(issues) != total:
            raise RuntimeError(
                f"Ожидалось {total} задач, получено {len(issues)}"
            )

    return issues


def main() -> None:
    issues = asyncio.run(fetch_issues())

    durations: Counter[int] = Counter()

    for issue in issues:
        fields = issue["fields"]

        created = datetime.fromisoformat(fields["created"])
        resolved = datetime.fromisoformat(fields["resolutiondate"])

        days = (resolved - created).days
        durations[days] += 1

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

    logger.info(
        "Обработка завершена. Всего задач: %d",
        sum(result.values()),
    )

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