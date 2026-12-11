import asyncio
import logging
import re
import tomllib
from pathlib import Path
from typing import Any

import aiohttp
import matplotlib.pyplot as plt

from jira_analytics.analytics import (
    calculate_lifetime_distribution,
    calculate_status_distribution,
    group_by_intervals,
)
from jira_analytics.charts import plot_histogram
from jira_analytics.jira_client import fetch_issues

logger = logging.getLogger(__name__)


def load_config(path: Path) -> dict[str, Any]:
    """Читает настройки Jira и проверяет параметры загрузки."""
    with path.open("rb") as file:
        config = tomllib.load(file)

    jira = config["jira"]
    if not isinstance(jira["base_url"], str) or not re.fullmatch(
        r"[A-Za-z][A-Za-z0-9_]*", jira["project"]
    ):
        raise ValueError("Проверьте base_url и project в разделе [jira]")
    for key in ("page_size", "concurrency", "timeout"):
        value = config["http"][key]
        if type(value) is not int or value <= 0:
            raise ValueError(f"http.{key} должен быть целым числом больше нуля")
    return config


def main() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )
    try:
        config = load_config(Path("config.toml"))
        jira = config["jira"]
        issues = asyncio.run(
            fetch_issues(
                jql=(
                    f"project = {jira['project']} "
                    "AND statusCategory = Done "
                    "AND resolutiondate IS NOT EMPTY "
                    "ORDER BY key ASC"
                ),
                fields=["created", "resolutiondate"],
                expand=["changelog"],
                base_url=jira["base_url"],
                **config["http"],
            )
        )
        if not issues:
            logger.info("Нет завершённых задач с датой решения")
            return
        result = group_by_intervals(calculate_lifetime_distribution(issues))
        statuses = calculate_status_distribution(issues)
    except TimeoutError:
        raise SystemExit("Превышено время ожидания ответа Jira") from None
    except (
        aiohttp.ClientError,
        OSError,
        KeyError,
        TypeError,
        ValueError,
        RuntimeError,
    ) as error:
        raise SystemExit(f"Ошибка: {error}") from None

    logger.info("Обработка завершена. Всего задач: %d", sum(result.values()))
    print("Время жизни:", result)
    plot_histogram(
        result,
        title="Распределение задач по времени жизни",
        xlabel="Время жизни задачи, полные дни",
        ylabel="Количество задач",
    )

    for status, durations in statuses.items():
        counts = group_by_intervals(durations)
        print(f"{status}:", counts)
        plot_histogram(
            counts,
            title=f"Распределение задач по времени в статусе «{status}»",
            xlabel="Время в статусе, полные дни",
            ylabel="Количество задач",
        )

    plt.show()


if __name__ == "__main__":
    main()
