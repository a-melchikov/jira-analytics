import argparse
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
REPORT_NUMBERS = range(1, 7)


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="jira-analytics",
        description="Построение графиков по задачам Jira",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""Номера графиков
  1  Время жизни задач
  2  Время в статусах
  3  Создание и закрытие по дням
  4  Топ-30 пользователей
  5  Трудозатраты
  6  Приоритеты""",
    )
    parser.add_argument(
        "--report",
        type=int,
        nargs="+",
        choices=REPORT_NUMBERS,
        action="extend",
        metavar="N",
        help="один или несколько номеров от 1 до 6 (по умолчанию все)",
    )
    parser.add_argument(
        "--config",
        type=Path,
        default=Path("config.toml"),
        metavar="FILE",
        help="путь к настройкам (по умолчанию config.toml)",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> None:
    """Строит выбранные графики в порядке указанных номеров."""
    args = parse_args(argv)
    selected = dict.fromkeys(args.report or REPORT_NUMBERS)
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )
    try:
        config = load_config(args.config)
        project = asyncio.run(load_project(config, include_history=2 in selected))
        if not project.all_issues:
            logger.info("В проекте нет задач")
            return

        reports = {
            1: (LifetimeReport(), project.completed),
            2: (StatusReport(), project.histories),
            3: (DailyReport(), project.all_issues),
            4: (UsersReport(), project.all_issues),
            5: (TimeSpentReport(), project.completed),
            6: (PriorityReport(), project.all_issues),
        }
        for number in selected:
            report, issues = reports[number]
            report.build(issues)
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
