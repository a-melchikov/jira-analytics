import json

import requests


def main():
    url = "https://issues.apache.org/jira/rest/api/2/search"

    headers = {
        "Accept": "application/json"
    }

    payload = {
        "fields": [
            "created",
            "resolutiondate",
            "status"
        ],
        "jql": "project = KAFKA AND statusCategory = Done",
        "maxResults": 2,
        "startAt": 0,
        "validateQuery": True
    }

    response = requests.post(
        url,
        json=payload,
        headers=headers,
        timeout=30
    )

    response.raise_for_status()

    print(json.dumps(
        response.json(),
        ensure_ascii=False,
        indent=4
    ))


if __name__ == "__main__":
    main()