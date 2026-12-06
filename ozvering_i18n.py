"""Язык игры и выбор локализованного дерева конфигов.

Модуль намеренно не зависит от ``campaign`` и ``view``: его импортируют
все слои, включая ``systems`` и ``naming``. Язык читается из настроек
клиента при первом обращении, поэтому после смены языка приложение
перезапускается и модульные пути конфигов сразу указывают на нужное
дерево.

Контент лежит в двух деревьях:

* ``configs/`` — русский оригинал;
* ``configs/en/`` — английские копии с той же структурой файлов.

``config_root()`` возвращает корень выбранного языка, а ``config_path()``
дополнительно умеет откатываться к русскому файлу, если перевод ещё не
готов. Это позволяет включать английский режим постепенно.
"""

from __future__ import annotations

import json
import os
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DEFAULT_LANGUAGE = "ru"
LANGUAGES = ("ru", "en")
LANGUAGE_LABELS = {"ru": "Русский", "en": "English"}
LANGUAGE_FLAGS = {"ru": "ru", "en": "us"}

_language = None
_catalog = None
_catalog_mtime = None
_patterns = None
_patterns_mtime = None

_PLACEHOLDER = re.compile(
    r"%[-+ 0-9.]*[sdrf]|\{[A-Za-z_0-9.]*\}|\{\}"
)
_CYRILLIC = re.compile(r"[А-Яа-яЁё]")


def _compile_patterns(catalog):
    """Шаблоны с подстановками: ``"День %s"`` -> ``"Day %s"``."""
    compiled = []
    for source, target in catalog.items():
        source = source.replace("%%", "%")
        target = target.replace("%%", "%")
        placeholders = list(_PLACEHOLDER.finditer(source))
        if not placeholders:
            continue
        parts = []
        pos = 0
        for match in placeholders:
            parts.append(re.escape(source[pos:match.start()]))
            parts.append("(.+?)")
            pos = match.end()
        parts.append(re.escape(source[pos:]))
        try:
            regex = re.compile("^%s$" % "".join(parts))
        except re.error:
            continue
        compiled.append(
            (regex, [m.group(0) for m in placeholders], target, len(source))
        )
    compiled.sort(key=lambda item: -item[3])
    return compiled


def _apply_pattern(regex, tokens, target, text):
    match = regex.match(text)
    if not match:
        return None
    positions = {}
    for index, token in enumerate(tokens, 1):
        positions.setdefault(token, []).append(index)
    used = {}
    result = []
    pos = 0
    for item in _PLACEHOLDER.finditer(target):
        result.append(target[pos:item.start()])
        token = item.group(0)
        group_indexes = positions.get(token)
        if group_indexes:
            seen = used.get(token, 0)
            group_index = group_indexes[min(seen, len(group_indexes) - 1)]
            used[token] = seen + 1
            result.append(match.group(group_index))
        else:
            result.append(token)
        pos = item.end()
    result.append(target[pos:])
    return "".join(result)


def _read_settings_language():
    override = os.environ.get("OZVERING_LANG")
    if override in LANGUAGES:
        return override
    try:
        from view.support.paths import settings_path

        raw = json.loads(settings_path().read_text(encoding="utf-8"))
    except (ImportError, OSError, ValueError):
        return DEFAULT_LANGUAGE
    value = str(raw.get("language") or "").strip().lower()
    return value if value in LANGUAGES else DEFAULT_LANGUAGE


def get_language():
    """Текущий язык: ``ru`` или ``en``."""
    global _language
    if _language is None:
        _language = _read_settings_language()
    return _language


def set_language(language):
    """Зафиксировать язык в памяти; запись в настройки делает клиент."""
    global _language
    value = str(language or "").strip().lower()
    if value not in LANGUAGES:
        raise ValueError("неизвестный язык: %r" % language)
    _language = value
    return value


def is_english():
    return get_language() == "en"


def configs_root():
    """Корень конфигов текущего языка."""
    base = ROOT / "configs"
    if get_language() == DEFAULT_LANGUAGE:
        return base
    localized = base / get_language()
    return localized if localized.is_dir() else base


def config_root():
    """Совместимое имя корня конфигов для модулей проекта."""
    return configs_root()


def config_path(*parts):
    """Путь к файлу конфига с откатом на русский оригинал."""
    relative = Path(*parts)
    localized = configs_root() / relative
    if localized.exists():
        return localized
    return ROOT / "configs" / relative


def _catalog_path():
    return ROOT / "configs" / "i18n" / "en.json"


def load_ui_catalog():
    """Каталог переводов жёстко зашитых строк интерфейса."""
    global _catalog, _catalog_mtime, _patterns, _patterns_mtime
    path = _catalog_path()
    try:
        mtime = path.stat().st_mtime
    except OSError:
        _catalog, _catalog_mtime = {}, None
        _patterns, _patterns_mtime = [], None
        return _catalog
    if (
        _catalog is not None
        and _catalog_mtime == mtime
        and _patterns_mtime == mtime
    ):
        return _catalog
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        raw = {}
    _catalog = {
        str(key): str(value)
        for key, value in raw.items()
        if isinstance(key, str) and isinstance(value, str)
    }
    _catalog_mtime = mtime
    _patterns = _compile_patterns(_catalog)
    _patterns_mtime = mtime
    return _catalog


def translate_text(text):
    """Перевести готовую строку интерфейса, если есть перевод.

    Кроме точного совпадения поддерживаются составные подписи вида
    ``"Здоровье: 42"`` и ``"День 3"``: переводится ведущая часть, а
    числовой хвост сохраняется.
    """
    if not is_english() or not isinstance(text, str) or not text:
        return text
    catalog = load_ui_catalog()
    translated = catalog.get(text)
    if translated is not None:
        return translated
    if _CYRILLIC.search(text):
        for regex, tokens, target, _length in _patterns or ():
            result = _apply_pattern(regex, tokens, target, text)
            if result is not None:
                if not _CYRILLIC.search(result):
                    return result
                text = result
                break
    split = None
    for separator in (": ", " — ", " – ", " · "):
        index = text.find(separator)
        if index > 0 and (split is None or index < split[0]):
            split = (index, separator)
    if split is not None:
        index, separator = split
        head = text[:index]
        tail = text[index + len(separator):]
        head_translated = translate_text(head)
        tail_translated = translate_text(tail)
        if head_translated != head or tail_translated != tail:
            return "%s%s%s" % (
                head_translated,
                separator,
                tail_translated,
            )
    parts = text.rsplit(" ", 1)
    if len(parts) == 2 and parts[1].replace(".", "", 1).isdigit():
        head_translated = catalog.get(parts[0])
        if head_translated is not None:
            return "%s %s" % (head_translated, parts[1])
    return text


def tr(ru, en=None, **kwargs):
    """Строка интерфейса: русский и английский варианты рядом."""
    text = en if en is not None and is_english() else ru
    if kwargs:
        try:
            text = text.format(**kwargs)
        except (KeyError, IndexError, ValueError):
            pass
    return text


__all__ = [
    "DEFAULT_LANGUAGE",
    "LANGUAGES",
    "LANGUAGE_FLAGS",
    "LANGUAGE_LABELS",
    "config_path",
    "config_root",
    "configs_root",
    "get_language",
    "is_english",
    "load_ui_catalog",
    "set_language",
    "tr",
    "translate_text",
]
