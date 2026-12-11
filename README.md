# Программное средство для Аналитики задач

Работает через REST API v2 (проект Apache Kafka) и строит разные графики.

## Запуск

Понадобятся uv, Python 3.15. Выполните из корня проекта

```bash
uv run jira-analytics
```

## Настройки

Программа читает [config.toml](config.toml).

| Параметр | Назначение | По умолчанию |
| --- | --- | --- |
| `jira.base_url` | Адрес Jira | `https://issues.apache.org/jira` |
| `jira.project` | Ключ проекта | `KAFKA` |
| `http.page_size` | Запрашиваемое число задач на странице | 500 |
| `http.concurrency` | Максимальное число одновременных запросов | 4 |
| `http.timeout` | Таймаут одного запроса | 30 |
