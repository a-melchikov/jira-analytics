# Программное средство для Аналитики задач

Программа загружает задачи через Jira REST API v2 и строит шесть графиков. По умолчанию выбран проект Apache Kafka.

## Запуск

Понадобятся uv, Python 3.15. Выполните из корня проекта

```bash
uv run jira-analytics
```

Без параметров программа строит все шесть графиков.

```bash
# Один график
uv run jira-analytics --report 3

# Несколько графиков
uv run jira-analytics --report 1 3 5

# Другой файл настроек для всех или выбранных графиков
uv run jira-analytics --config config.toml

# Справка и номера графиков
uv run jira-analytics --help
```

Путь к файлу настроек указывается относительно текущего каталога или полностью. В качестве образца используйте [config.toml](config.toml).

## Где искать код графика

| № | График | Модуль | Данные |
|---|---|---|---|
| 1 | Время жизни | [lifetime.py](src/jira_analytics/reports/lifetime.py) | Завершённые задачи |
| 2 | Время в статусах | [statuses.py](src/jira_analytics/reports/statuses.py) | История завершённых задач |
| 3 | Создание и закрытие по дням | [daily.py](src/jira_analytics/reports/daily.py) | Все задачи |
| 4 | Топ-30 пользователей | [users.py](src/jira_analytics/reports/users.py) | Все задачи |
| 5 | Трудозатраты | [time_spent.py](src/jira_analytics/reports/time_spent.py) | Завершённые задачи с зарегистрированным временем |
| 6 | Приоритеты | [priorities.py](src/jira_analytics/reports/priorities.py) | Все задачи |

## Настройки

Программа читает [config.toml](config.toml).

| Параметр | Назначение | По умолчанию |
| --- | --- | --- |
| `jira.base_url` | Адрес Jira | `https://issues.apache.org/jira` |
| `jira.project` | Ключ проекта | `KAFKA` |
| `http.page_size` | Запрашиваемое число задач на странице | 500 |
| `http.concurrency` | Максимальное число одновременных запросов | 4 |
| `http.timeout` | Таймаут одного запроса | 30 |
