import asyncio
import logging
from pathlib import Path

import aiohttp
import matplotlib.pyplot as plt

from jira_analytics.config import load_config
from jira_analytics.issues import load_project
from jira_analytics.reports.daily import DailyReport
from jira_analytics.reports.lifetime import LifetimeReport
from jira_analytics.reports.priorities import PriorityReport
from jira_analytics.reports.statuses import StatusReport
from jira_analytics.reports.time_spent import TimeSpentReport
from jira_analytics.reports.users import UsersReport

logger = logging.getLogger(__name__)


def main() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )
    try:
        config = load_config(Path("config.toml"))
        project = asyncio.run(load_project(config))
        if not project.all_issues:
            logger.info("В проекте нет задач")
            return

        LifetimeReport().build(project.completed)
        StatusReport().build(project.histories)
        DailyReport().build(project.all_issues)
        UsersReport().build(project.all_issues)
        TimeSpentReport().build(project.completed)
        PriorityReport().build(project.all_issues)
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

    plt.show()


if __name__ == "__main__":
    main()
