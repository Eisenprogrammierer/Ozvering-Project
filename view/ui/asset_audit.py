"""Аудит ассетов: какие изображения контент требует, но не находит.

Загрузчик умеет подставлять плейсхолдер, поэтому отсутствие файла не
ломает игру. Но перед релизом это должно быть видно: аудит собирает
ссылки из сюжетов и ``presentation.json`` и сравнивает их с
``assets/images``. Пока ``use_placeholders`` включён, аудит только
предупреждает; когда владелец выключает плейсхолдеры, отсутствие файла
становится ошибкой.

Запуск::

    python -m view.ui.asset_audit
    python -m view.ui.asset_audit --strict
"""

from __future__ import annotations
from ozvering_i18n import config_root

import argparse
import json
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[2]
PRESENTATION_PATH = config_root() / "view" / "presentation.json"
IMAGE_KEYS = ("image", "background", "portrait", "icon", "illustration")


def _storylines_dir():
    from view.support import storyline

    return Path(storyline.STORYLINES_DIR)


def _iter_strings(value, key=None):
    if isinstance(value, str):
        if key in IMAGE_KEYS:
            yield value
        return
    if isinstance(value, dict):
        for child_key, child in value.items():
            yield from _iter_strings(child, str(child_key))
    elif isinstance(value, list):
        for child in value:
            yield from _iter_strings(child, key)


def _storyline_assets():
    names = set()
    root = _storylines_dir()
    if not root.is_dir():
        return names
    for path in sorted(root.rglob("*.json")):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        names.update(_iter_strings(data))
    return names


def _presentation_assets():
    try:
        data = json.loads(PRESENTATION_PATH.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return set(), True
    names = set()
    for key in ("required_assets", "images", "assets"):
        value = data.get(key)
        if isinstance(value, list):
            names.update(str(item) for item in value if item)
        elif isinstance(value, dict):
            names.update(str(item) for item in value if item)
    return names, bool(data.get("use_placeholders", True))


def required_assets():
    names = _storyline_assets()
    extra, _ = _presentation_assets()
    return sorted(names | extra)


def missing_assets(names=None):
    from .asset_loader import AssetLoader

    missing = []
    for name in sorted(names if names is not None else required_assets()):
        if not AssetLoader.asset_exists(name):
            missing.append(name)
    return missing


def placeholders_enabled():
    _, enabled = _presentation_assets()
    return enabled


def audit(strict=False):
    missing = missing_assets()
    enabled = placeholders_enabled()
    if missing:
        print(
            "Ассеты не найдены (%d), плейсхолдеры: %s"
            % (len(missing), "вкл" if enabled else "выкл")
        )
        for name in missing:
            print("  - %s" % name)
    else:
        print("Все требуемые ассеты на месте.")
    return 1 if (strict or not enabled) and missing else 0


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--strict",
        action="store_true",
        help="считать отсутствие ассетов ошибкой даже с плейсхолдерами",
    )
    args = parser.parse_args(argv)
    return audit(strict=args.strict)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
