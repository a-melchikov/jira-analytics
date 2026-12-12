from collections import Counter

import matplotlib.pyplot as plt
from matplotlib.ticker import MaxNLocator

from jira_analytics.issues import Issue
from jira_analytics.reports.base import Report


class UsersReport(Report[list[tuple[str, int]]]):
    def calculate(self, issues: list[Issue]) -> list[tuple[str, int]]:
        """Считает задачу один раз для каждого исполнителя или автора."""
        counts = Counter()
        users = {}
        for issue in issues:
            fields = issue["fields"]
            participants = {
                user["key"]: user
                for user in (fields.get("assignee"), fields.get("reporter"))
                if user
            }
            users.update(participants)
            counts.update(participants.keys())

        top = counts.most_common(30)
        names = Counter(users[key]["displayName"] for key, _ in top)
        result = []
        for key, count in top:
            name = users[key]["displayName"]
            if names[name] > 1:
                name = f"{name} ({users[key].get('name') or key})"
            result.append((name, count))
        return result

    def plot(self, data: list[tuple[str, int]]) -> None:
        """Показывает пользователей с наибольшим количеством задач."""
        if not data:
            return

        names, counts = zip(*data)
        _, ax = plt.subplots(figsize=(12, 9), layout="constrained")
        bars = ax.barh(range(len(data)), counts, color="#2171b5")
        ax.set_yticks(range(len(data)), names, fontsize=9)
        ax.invert_yaxis()
        ax.bar_label(bars, padding=4, fontsize=9)
        ax.set_title(
            f"Топ-{len(data)} пользователей по числу задач в роли исполнителя или автора"
        )
        ax.set_xlabel("Количество задач")
        ax.xaxis.set_major_locator(MaxNLocator(integer=True))
        ax.set_axisbelow(True)
        ax.grid(axis="x", alpha=0.25)
        ax.margins(x=0.08, y=0.015)
