import matplotlib.pyplot as plt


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
