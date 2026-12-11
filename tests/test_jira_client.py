from unittest import IsolatedAsyncioTestCase

import aiohttp
from aiohttp import web
from aiohttp.test_utils import TestServer

from jira_analytics.jira_client import fetch_issues


class JiraClientTests(IsolatedAsyncioTestCase):
    async def test_stop_on_http_error(self):
        offsets = []

        async def search(request):
            start = (await request.json())["startAt"]
            offsets.append(start)
            if start == 0:
                return web.json_response({"total": 3, "issues": [{"id": 1}]})
            return web.Response(status=500)

        app = web.Application()
        app.router.add_post("/rest/api/2/search", search)
        async with TestServer(app) as server:
            with self.assertRaises(aiohttp.ClientResponseError) as error:
                await fetch_issues(
                    "project = TEST",
                    ["created"],
                    base_url=str(server.make_url("/")),
                    page_size=1,
                    concurrency=1,
                    timeout=5,
                )

        self.assertEqual(error.exception.status, 500)
        self.assertEqual(offsets, [0, 1])
