import asyncio
import logging
from itertools import batched
from typing import Any

import aiohttp

logger = logging.getLogger(__name__)


async def fetch_issues(
    jql: str,
    fields: list[str],
    expand: list[str] | None = None,
    *,
    base_url: str,
    page_size: int,
    concurrency: int,
    timeout: int,
) -> list[dict[str, Any]]:
    """Загружает все страницы результатов JQL."""
    url = f"{base_url.rstrip('/')}/rest/api/2/search"
    payload: dict[str, Any] = {"fields": fields, "jql": jql, "maxResults": page_size}
    if expand:
        payload["expand"] = expand

    logger.info("Начало получения задач")

    async with aiohttp.ClientSession(
        headers={"Accept": "application/json"},
        timeout=aiohttp.ClientTimeout(total=timeout),
        raise_for_status=True,
    ) as session:

        async def fetch_page(start_at: int) -> dict[str, Any]:
            async with session.post(
                url,
                json={**payload, "startAt": start_at},
            ) as response:
                page = await response.json()
            if (
                not isinstance(page, dict)
                or not isinstance(page.get("issues"), list)
                or not all(isinstance(issue, dict) for issue in page["issues"])
                or page.get("startAt", start_at) != start_at
            ):
                raise ValueError(f"Некорректная страница Jira (startAt={start_at})")
            return page

        first_page = await fetch_page(0)

        total: int = first_page["total"]
        issues: list[dict[str, Any]] = first_page["issues"]
        actual_size = len(issues)

        logger.info("Получено задач: %d/%d", len(issues), total)

        if total == actual_size:
            return issues

        if not issues:
            raise RuntimeError("Получена пустая первая страница")

        offsets = range(actual_size, total, actual_size)
        for batch in batched(offsets, concurrency):
            pages = await asyncio.gather(*(fetch_page(offset) for offset in batch))
            for page in pages:
                issues.extend(page["issues"])

            logger.info("Получено задач: %d/%d", len(issues), total)

        if len(issues) != total:
            raise RuntimeError(
                f"Ожидалось {total} задач, получено {len(issues)}"
            )

    return issues
