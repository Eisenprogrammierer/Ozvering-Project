"""Пользовательские каталоги игры.

Исходники, контент и тесты живут в дереве репозитория, а журналы,
сохранения и настройки — в пользовательском data-dir. Переменная
``OZVERING_DATA_DIR`` переопределяет корень (удобно для портативной
сборки и тестов), иначе используется XDG.
"""

from __future__ import annotations

import os
from pathlib import Path

APP_DIR_NAME = "ozvering"


def data_root() -> Path:
    """Корень пользовательских данных."""
    override = os.environ.get("OZVERING_DATA_DIR")
    if override:
        return Path(os.path.expanduser(override)).resolve()
    xdg = os.environ.get("XDG_DATA_HOME")
    base = (
        Path(os.path.expanduser(xdg))
        if xdg
        else Path.home() / ".local" / "share"
    )
    return (base / APP_DIR_NAME).resolve()


def logs_dir() -> Path:
    return data_root() / "logs"


def saves_dir() -> Path:
    return data_root() / "saves" / "campaign"


def settings_path() -> Path:
    return data_root() / "settings.json"


def automata_dir() -> Path:
    return data_root() / "automata"


def automata_settings_path() -> Path:
    return automata_dir() / "settings.json"


def ensure_dir(path: Path) -> Path:
    path.mkdir(parents=True, exist_ok=True)
    return path


__all__ = [
    "APP_DIR_NAME",
    "automata_dir",
    "automata_settings_path",
    "data_root",
    "ensure_dir",
    "logs_dir",
    "saves_dir",
    "settings_path",
]
