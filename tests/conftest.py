"""Общая настройка тестов: изолированный JSON-контент.

Рабочие каталоги `configs/` и `campaigns/` содержат игровой контент, но
тесты подменяют их небольшим стабильным набором в
`tests/fixtures/content/`. Это держит проверки механик независимыми от
сюжетного наполнения и не смешивает тестовые шаблоны с игровыми.
"""

import json
import os
from pathlib import Path

import pytest

# Тесты по умолчанию идут на русском контенте, как в CI, и не зависят от
# языка, выбранного игроком в ``settings.json``. Английский прогон
# включается явно: ``OZVERING_LANG=en pytest``.
os.environ.setdefault("OZVERING_LANG", "ru")
TEST_LANGUAGE = os.environ["OZVERING_LANG"]
SETTINGS_FILE = None

FIXTURE_ROOT = Path(__file__).resolve().parent / "fixtures" / "content"


@pytest.fixture(autouse=True)
def quiet_campaign_stats(monkeypatch):
    """По умолчанию не писать файловый аудит из тестов.

    Тесты, которые проверяют сам журнал, включают его явно через
    ``OZVERIN_STATS=1`` и временный ``OZVERIN_STATS_LOG``.
    """
    monkeypatch.setenv("OZVERIN_STATS", "0")
    yield
    import campaign.audit as audit

    audit.reset()


@pytest.fixture(scope="session", autouse=True)
def isolated_json_content(tmp_path_factory):
    """Подменить корни контента на тестовый набор на всю сессию."""
    global SETTINGS_FILE
    import automata.storage as automata_storage
    import campaign.__main__ as campaign_cli
    import campaign.cognition.backends as cognition_backends
    import campaign.preset as campaign_preset
    import campaign.roles as campaign_roles
    import campaign.strategy as campaign_strategy
    import campaign.world as campaign_world
    import naming.catalog as naming_catalog
    import naming.people as naming_people
    import systems.environment as systems_environment
    import systems.events as systems_events
    import systems.playwright as systems_playwright
    import view.support.config_loader as view_config_loader
    import view.support.content as view_content
    import view.support.storyline as view_storyline
    import view.support.settings_store as settings_store

    configs = FIXTURE_ROOT / "configs"
    settings_dir = tmp_path_factory.mktemp("settings")
    SETTINGS_FILE = settings_dir / "settings.json"
    SETTINGS_FILE.write_text(
        json.dumps({"version": 1, "language": TEST_LANGUAGE}),
        encoding="utf-8",
    )
    patch = pytest.MonkeyPatch()
    patch.setattr(settings_store, "SETTINGS_PATH", SETTINGS_FILE)
    patch.setattr(
        campaign_world,
        "DEFAULT_WORLD_PATH",
        configs / "worlds" / "agora_world.json",
    )
    patch.setattr(
        campaign_world,
        "DEFAULT_BIOGRAPHY_PATH",
        configs / "worlds" / "biography.json",
    )
    patch.setattr(
        campaign_world,
        "DEFAULT_WORLD_HANDLERS",
        configs / "worlds" / "handlers",
    )
    patch.setattr(campaign_roles, "default_root", lambda: configs / "roles")
    patch.setattr(campaign_roles, "_DEFAULT", None)
    patch.setattr(
        campaign_strategy,
        "DEFAULT_STRATEGY_PATH",
        configs / "strategy" / "agora_charter.json",
    )
    patch.setattr(
        campaign_preset,
        "default_root",
        lambda: configs / "campaigns",
    )
    patch.setattr(
        cognition_backends,
        "default_config_path",
        lambda: configs / "cognition" / "backends.json",
    )
    patch.setattr(
        campaign_cli,
        "default_templates_root",
        lambda: configs / "campaigns",
    )
    patch.setattr(automata_storage, "ROOT", configs / "automata")
    patch.setattr(
        systems_events,
        "default_root",
        lambda: configs / "systems",
    )
    patch.setattr(systems_events, "_DEFAULT", None)
    patch.setattr(
        systems_environment,
        "default_root",
        lambda: configs / "systems",
    )
    patch.setattr(systems_environment, "_DEFAULT", None)
    patch.setattr(
        systems_playwright,
        "default_root",
        lambda: configs / "systems",
    )
    patch.setattr(systems_playwright, "_DEFAULT_CONFIG", None)
    patch.setattr(
        naming_catalog,
        "default_root",
        lambda: configs / "naming",
    )
    patch.setattr(
        naming_people,
        "default_root",
        lambda: configs / "naming",
    )
    patch.setattr(naming_people, "_DEFAULT", None)
    patch.setattr(naming_people, "_DEFAULT_POLICIES", None)
    naming_catalog.default_catalog.cache_clear()
    patch.setattr(view_config_loader, "ROOT", FIXTURE_ROOT)
    patch.setattr(view_content, "ROOT", FIXTURE_ROOT)
    patch.setattr(
        view_storyline,
        "STORYLINES_DIR",
        str(configs / "storylines"),
    )

    yield

    naming_catalog.default_catalog.cache_clear()
    patch.undo()


@pytest.fixture(autouse=True)
def stable_language():
    """Вернуть язык и настройки к базовому перед каждым тестом.

    ``App`` при старте применяет ``language`` из ``settings.json``. Без
    сброса один тест мог переключить глобальный язык и повлиять на все
    последующие.
    """

    if SETTINGS_FILE is not None:
        SETTINGS_FILE.write_text(
            json.dumps({"version": 1, "language": TEST_LANGUAGE}),
            encoding="utf-8",
        )
    import ozvering_i18n as i18n

    i18n._language = TEST_LANGUAGE
    yield
