import logging
from collections import Counter
from datetime import datetime
from typing import Any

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
            response = session.post(
                url, json=payload, headers=headers, timeout=30
            )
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

    result: dict[int, int] = dict(sorted(durations.items()))

    logger.info("Обработка завершена. Всего задач: %d", sum(result.values()))

    print(result)


if __name__ == "__main__":
    main()