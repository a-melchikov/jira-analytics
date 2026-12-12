import logging
from datetime import datetime
from typing import Any, NamedTuple

import aiohttp

from jira_analytics.jira_client import fetch_issues

logger = logging.getLogger(__name__)

type Issue = dict[str, Any]

ISSUE_FIELDS = [
    "created",
    "resolutiondate",
    "status",
    "assignee",
    "reporter",
    "timespent",
    "priority",
]


class ProjectIssues(NamedTuple):
    """Выборки для графиков."""

    all_issues: list[Issue]
    completed: list[Issue]
    histories: list[Issue]


def issue_dates(issue: Issue) -> tuple[datetime, datetime | None]:
    """Возвращает дату создания и, если задача решена, дату решения."""
    try:
        fields = issue["fields"]
        created = datetime.fromisoformat(fields["created"])
        value = fields["resolutiondate"]
        resolved = datetime.fromisoformat(value) if value else None
        if resolved is None or resolved >= created:
            return created, resolved
    except (KeyError, TypeError, ValueError, OverflowError) as error:
        raise ValueError(
            f"Задача {issue.get('key', '?')}: проверьте created и resolutiondate"
        ) from error
    raise ValueError(f"Задача {issue.get('key', '?')}: решение раньше создания")


async def load_project(
    config: dict[str, Any], *, include_history: bool = True
) -> ProjectIssues:
    """Загружает задачи проекта и отдельно историю для графика по статусам."""
    jira = config["jira"]
    project = f"project = {jira['project']}"
    connection = {"base_url": jira["base_url"], **config["http"]}
    issues = await fetch_issues(
        jql=f"{project} ORDER BY key ASC",
        fields=ISSUE_FIELDS,
        **connection,
    )
    completed = [
        issue
        for issue in issues
        if issue["fields"]["status"]["statusCategory"]["key"] == "done"
        and issue["fields"]["resolutiondate"]
    ]
    histories = []
    if include_history and completed:
        try:
            histories = await fetch_issues(
                jql=f"{project} AND statusCategory = Done "
                "AND resolutiondate IS NOT EMPTY ORDER BY key ASC",
                fields=["created", "resolutiondate"],
                expand=["changelog"],
                **connection,
            )
        except (aiohttp.ClientError, TimeoutError, RuntimeError) as error:
            logger.warning("График по статусам недоступен: %s", str(error) or "таймаут")

    return ProjectIssues(issues, completed, histories)
