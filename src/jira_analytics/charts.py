import matplotlib.pyplot as plt
from matplotlib.dates import AutoDateLocator, ConciseDateFormatter
from matplotlib.ticker import MaxNLocator

from jira_analytics.analytics import DailyStatistics


def plot_histogram(
    result: dict[str, int], title: str, xlabel: str, ylabel: str
) -> None:
    """Строит гистограмму по готовым интервалам и количеству задач."""
    plt.figure(num=title, figsize=(12, 6))

    bars = plt.bar(
        list(result.keys()),
        list(result.values()),
        width=0.85,
    )

    plt.bar_label(bars, padding=3, fontsize=9)
    plt.margins(y=0.1)

    plt.title(title)
    plt.xlabel(xlabel)
    plt.ylabel(ylabel)

    plt.gca().set_axisbelow(True)
    plt.gca().yaxis.set_major_locator(MaxNLocator(integer=True))
    plt.grid(axis="y", alpha=0.3)

    plt.tight_layout()


def plot_status_histograms(statuses: dict[str, dict[str, int]]) -> None:
    """Размещает гистограммы статусов в двух столбцах одного окна."""
    if not statuses:
        return

    rows = (len(statuses) + 1) // 2
    fig, axes = plt.subplots(
        rows, 2, figsize=(13, 3 * rows), squeeze=False, layout="constrained"
    )
    fig.suptitle("Распределение задач по времени в статусах", fontsize=15)
    for ax, (status, counts) in zip(axes.flat, sorted(statuses.items())):
        bars = ax.bar(list(counts), list(counts.values()), width=0.85)
        ax.bar_label(bars, padding=3, fontsize=8)
        ax.margins(y=0.15)
        ax.set_title(status)
        ax.tick_params(axis="x", labelsize=8, labelrotation=25)
        ax.set_axisbelow(True)
        ax.grid(axis="y", alpha=0.3)

    if len(statuses) % 2:
        axes[-1, -1].remove()
    fig.supxlabel("Время в статусе, полные дни")
    fig.supylabel("Количество задач")


def plot_daily_statistics(stats: DailyStatistics) -> None:
    """Показывает дневные значения и накопительные итоги"""
    if not stats.dates:
        return

    fig, (daily, cumulative) = plt.subplots(
        2, 1, sharex=True, figsize=(13, 8), layout="constrained"
    )
    fig.suptitle("Созданные и закрытые задачи", fontsize=15)
    for ax, title, created, resolved in (
        (daily, "За день", stats.created, stats.resolved),
        (cumulative, "Накопительный итог", stats.total_created, stats.total_resolved),
    ):
        marker = "o" if len(stats.dates) < 30 else None
        ax.plot(stats.dates, created, label="Создано", color="#2171b5", marker=marker)
        ax.plot(stats.dates, resolved, label="Закрыто", color="#d95f02", marker=marker)
        ax.set(title=title, ylabel="Количество задач", ylim=(0, None))
        ax.yaxis.set_major_locator(MaxNLocator(integer=True))
        ax.grid(alpha=0.25)
        ax.margins(x=0.01)

    daily.legend(loc="upper right", ncols=2)
    cumulative.legend(loc="upper left")
    locator = AutoDateLocator(minticks=4, maxticks=12)
    cumulative.xaxis.set_major_locator(locator)
    cumulative.xaxis.set_major_formatter(ConciseDateFormatter(locator))
    if len(stats.dates) < 10:
        cumulative.set_xticks(
            stats.dates, [day.strftime("%d.%m.%Y") for day in stats.dates]
        )
    cumulative.set_xlabel("Календарные дни (UTC)")


def plot_top_users(users: list[tuple[str, int]]) -> None:
    """Показывает пользователей с наибольшим количеством задач."""
    if not users:
        return

    names, counts = zip(*users)
    _, ax = plt.subplots(figsize=(12, 9), layout="constrained")
    bars = ax.barh(range(len(users)), counts, color="#2171b5")
    ax.set_yticks(range(len(users)), names, fontsize=9)
    ax.invert_yaxis()
    ax.bar_label(bars, padding=4, fontsize=9)
    ax.set_title(
        f"Топ-{len(users)} пользователей по числу задач в роли исполнителя или автора"
    )
    ax.set_xlabel("Количество задач")
    ax.xaxis.set_major_locator(MaxNLocator(integer=True))
    ax.set_axisbelow(True)
    ax.grid(axis="x", alpha=0.25)
    ax.margins(x=0.08, y=0.015)


def format_time_spent(seconds: int) -> str:
    """Форматирует трудозатраты без округления и перевода часов в рабочие дни."""
    hours, remainder = divmod(seconds, 3600)
    minutes, seconds = divmod(remainder, 60)
    parts = [(hours, "ч"), (minutes, "мин"), (seconds, "с")]
    return " ".join(f"{value} {unit}" for value, unit in parts if value) or "0 с"
