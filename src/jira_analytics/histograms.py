from collections import Counter
from math import inf

import matplotlib.pyplot as plt
from matplotlib.axes import Axes
from matplotlib.ticker import MaxNLocator

INTERVALS = {
    **{str(day): (day, day) for day in range(7)},
    "7–14": (7, 14),
    "15–30": (15, 30),
    "31–90": (31, 90),
    "91–180": (91, 180),
    "181–365": (181, 365),
    "366+": (366, inf),
}


def group_by_intervals(durations: Counter[int]) -> dict[str, int]:
    """Объединяет значения по интервалам с включёнными границами."""
    return {
        label: sum(count for days, count in durations.items() if lower <= days <= upper)
        for label, (lower, upper) in INTERVALS.items()
    }


def draw_bars(
    ax: Axes, counts: dict[str, int], *, fontsize: int, margin: float
) -> None:
    """Рисует столбцы с подписями на заданных осях."""
    bars = ax.bar(list(counts), list(counts.values()), width=0.85)
    ax.bar_label(bars, padding=3, fontsize=fontsize)
    ax.margins(y=margin)
    ax.set_axisbelow(True)
    ax.grid(axis="y", alpha=0.3)


def plot_histogram(
    result: dict[str, int], title: str, xlabel: str, ylabel: str = "Количество задач"
) -> None:
    """Открывает отдельное окно с распределением задач."""
    fig, ax = plt.subplots(num=title, figsize=(12, 6))
    draw_bars(ax, result, fontsize=9, margin=0.1)
    ax.set(title=title, xlabel=xlabel, ylabel=ylabel)
    ax.yaxis.set_major_locator(MaxNLocator(integer=True))
    fig.tight_layout()
