import re
import tomllib
from pathlib import Path
from typing import Any


def load_config(path: Path) -> dict[str, Any]:
    """Читает настройки и проверяет параметры загрузки."""
    with path.open("rb") as file:
        config = tomllib.load(file)

    jira = config["jira"]
    if not isinstance(jira["base_url"], str) or not re.fullmatch(
        r"[A-Za-z][A-Za-z0-9_]*", jira["project"]
    ):
        raise ValueError("Проверьте base_url и project в разделе [jira]")
    for key in ("page_size", "concurrency", "timeout"):
        value = config["http"][key]
        if type(value) is not int or value <= 0:
            raise ValueError(f"http.{key} должен быть целым числом больше нуля")
    return config
