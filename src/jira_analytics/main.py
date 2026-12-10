from collections import Counter
from datetime import datetime
from typing import Any

import requests


def main() -> None:
    url: str = "https://issues.apache.org/jira/rest/api/2/search"

    headers: dict[str, str] = {"Accept": "application/json"}

    payload: dict[str, Any] = {
        "fields": ["created", "resolutiondate"],
        "jql": "project = KAFKA AND statusCategory = Done",
        "maxResults": 100,
        "startAt": 0,
    }

    response = requests.post(url, json=payload, headers=headers, timeout=30)

    response.raise_for_status()

    issues = response.json()["issues"]
    durations = Counter()

    for issue in issues:
        fields = issue["fields"]

        created: datetime = datetime.fromisoformat(fields["created"])
        resolved: datetime = datetime.fromisoformat(fields["resolutiondate"])

        days: int = (resolved - created).days
        durations[days] += 1

    result: dict[int, int] = dict(sorted(durations.items()))

    print(result)


if __name__ == "__main__":
    main()
