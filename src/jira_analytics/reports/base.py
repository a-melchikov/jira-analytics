from abc import ABC, abstractmethod

from jira_analytics.histograms import plot_histogram
from jira_analytics.issues import Issue


class Report[T](ABC):
    """Рассчитывает статистику и строит график по выбранным задачам."""

    def build(self, issues: list[Issue]) -> None:
        if not issues:
            return

        data = self.calculate(issues)
        self.plot(data)

    @abstractmethod
    def calculate(self, issues: list[Issue]) -> T:
        """Возвращает данные для графика."""

    @abstractmethod
    def plot(self, data: T) -> None:
        """Строит график по результату расчёта."""


class HistogramReport(Report[dict[str, int]]):
    """Строит гистограмму."""

    title: str
    xlabel: str

    def plot(self, data: dict[str, int]) -> None:
        if data:
            plot_histogram(data, title=self.title, xlabel=self.xlabel)
