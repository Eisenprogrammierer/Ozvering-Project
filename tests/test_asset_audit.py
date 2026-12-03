"""Аудит ассетов: ссылки контента должны находить файлы."""

from view.ui import asset_audit


def test_storyline_image_references_are_collected():
    names = asset_audit.required_assets()
    assert names
    assert all(isinstance(name, str) and name for name in names)


def test_existing_assets_have_no_missing_files():
    assert asset_audit.missing_assets(["scenes/intro_1"]) == []
    assert asset_audit.missing_assets(["definitely_missing_asset"]) == [
        "definitely_missing_asset"
    ]


def test_missing_asset_is_reported(monkeypatch):
    monkeypatch.setattr(
        asset_audit,
        "required_assets",
        lambda: ["definitely_missing_asset"],
    )
    assert asset_audit.missing_assets() == ["definitely_missing_asset"]
    assert asset_audit.audit(strict=True) == 1


def test_placeholders_do_not_fail_non_strict_audit(monkeypatch):
    monkeypatch.setattr(
        asset_audit,
        "required_assets",
        lambda: ["definitely_missing_asset"],
    )
    monkeypatch.setattr(
        asset_audit, "placeholders_enabled", lambda: True
    )
    assert asset_audit.audit(strict=False) == 0


def test_no_placeholders_makes_missing_asset_fatal(monkeypatch):
    monkeypatch.setattr(
        asset_audit,
        "required_assets",
        lambda: ["definitely_missing_asset"],
    )
    monkeypatch.setattr(
        asset_audit, "placeholders_enabled", lambda: False
    )
    assert asset_audit.audit(strict=False) == 1
