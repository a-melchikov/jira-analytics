import asyncio
import logging
import re
import tomllib
from pathlib import Path
from typing import Any

import aiohttp
import matplotlib.pyplot as plt

from jira_analytics.analytics import (
    calculate_daily_statistics,
    calculate_lifetime_distribution,
    calculate_priority_distribution,
    calculate_status_distribution,
    calculate_time_spent_distribution,
    calculate_top_users,
    group_by_intervals,
)
from jira_analytics.charts import (
    format_time_spent,
    plot_daily_statistics,
    plot_histogram,
    plot_status_histograms,
    plot_top_users,
)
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
        project = f"project = {jira['project']}"
        issues = asyncio.run(
            fetch_issues(
                jql=f"{project} ORDER BY key ASC",
                fields=[
                    "created",
                    "resolutiondate",
                    "status",
                    "assignee",
                    "reporter",
                    "timespent",
                    "priority",
                ],
                base_url=jira["base_url"],
                **config["http"],
            )
        )
        if not issues:
            logger.info("В проекте нет задач")
            return

        daily = calculate_daily_statistics(issues)
        top_users = calculate_top_users(issues)
        priorities = calculate_priority_distribution(issues)
        done = [
            issue
            for issue in issues
            if issue["fields"]["status"]["statusCategory"]["key"] == "done"
            and issue["fields"]["resolutiondate"]
        ]
        result = group_by_intervals(calculate_lifetime_distribution(done))
        time_spent = calculate_time_spent_distribution(done)
        statuses = {}
        if done:
            try:
                histories = asyncio.run(
                    fetch_issues(
                        jql=f"{project} AND statusCategory = Done "
                        "AND resolutiondate IS NOT EMPTY ORDER BY key ASC",
                        fields=["created", "resolutiondate"],
                        expand=["changelog"],
                        base_url=jira["base_url"],
                        **config["http"],
                    )
                )
            except (aiohttp.ClientError, TimeoutError, RuntimeError) as error:
                logger.warning(
                    "График по статусам недоступен: %s", str(error) or "таймаут"
                )
            else:
                statuses = calculate_status_distribution(histories)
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

    logger.info(
        "Всего создано: %d, закрыто: %d",
        daily.total_created[-1],
        daily.total_resolved[-1],
    )
    if done:
        print("Время жизни:", result)
        plot_histogram(
            result,
            title="Распределение задач по времени жизни",
            xlabel="Время жизни задачи, полные дни",
            ylabel="Количество задач",
        )

    status_counts = {
        status: group_by_intervals(durations) for status, durations in statuses.items()
    }
    for status, counts in status_counts.items():
        print(f"{status}:", counts)
    plot_status_histograms(status_counts)

    plot_daily_statistics(daily)
    plot_top_users(top_users)
    if time_spent:
        logger.info(
            "Задач с зарегистрированными трудозатратами: %d из %d",
            time_spent.total(),
            len(done),
        )
        plot_histogram(
            {format_time_spent(s): count for s, count in sorted(time_spent.items())},
            title="Распределение завершённых задач по трудозатратам",
            xlabel="Зарегистрированное время на задачу",
            ylabel="Количество задач",
        )
    else:
        logger.info("Нет завершённых задач с зарегистрированными трудозатратами")
    plot_histogram(
        priorities,
        title="Распределение задач по приоритетам",
        xlabel="Приоритет (Priority)",
        ylabel="Количество задач",
    )
    plt.show()


if __name__ == "__main__":
    main()
