import matplotlib.pyplot as plt


def plot_histogram(
    result: dict[str, int], title: str, xlabel: str, ylabel: str
) -> None:
    """Строит гистограмму по готовым интервалам и количеству задач."""
    plt.figure(figsize=(12, 6))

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
    plt.show()
