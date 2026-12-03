"""Пользовательские каталоги не должны зависеть от дерева репозитория."""

from pathlib import Path

from view.support import paths


def test_data_root_honours_explicit_override(tmp_path, monkeypatch):
    monkeypatch.setenv("OZVERING_DATA_DIR", str(tmp_path))
    monkeypatch.delenv("XDG_DATA_HOME", raising=False)

    assert paths.data_root() == tmp_path.resolve()
    assert paths.logs_dir() == tmp_path.resolve() / "logs"
    assert paths.saves_dir() == tmp_path.resolve() / "saves" / "campaign"
    assert paths.settings_path() == tmp_path.resolve() / "settings.json"
    assert paths.automata_dir() == tmp_path.resolve() / "automata"
    assert (
        paths.automata_settings_path()
        == tmp_path.resolve() / "automata" / "settings.json"
    )


def test_data_root_uses_xdg_when_override_is_absent(tmp_path, monkeypatch):
    monkeypatch.delenv("OZVERING_DATA_DIR", raising=False)
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path))

    assert paths.data_root() == (tmp_path / "ozvering").resolve()


def test_logging_creates_data_directory(tmp_path, monkeypatch):
    monkeypatch.setenv("OZVERING_DATA_DIR", str(tmp_path))
    from view.support import log_journal

    target = tmp_path / "logs" / "game.log"
    assert log_journal.configure_logging(True, path=str(target)) == str(
        target
    )
    assert target.is_file()
    log_journal.configure_logging(False)


def test_default_saves_dir_is_a_path():
    from view.support import save_system

    assert isinstance(save_system.SAVES_DIR, Path)
    assert save_system.SAVES_DIR.name == "campaign"
