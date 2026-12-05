# Release: single-player game

> **Status:** the format is fixed; the readiness checklist is maintained in
> [`TODO.md`](TODO.md). Server and network loops are not part of the release.

## 1. Format

- Single-player game for one player: client, local saves, local journal and
  settings.
- No network authority, accounts, cloud saves or background server. World
  time is advanced by the client.
- User data lives outside the repository tree: `OZVERING_DATA_DIR`, otherwise
  the XDG data-dir (`~/.local/share/ozvering`).
- Content, balance and assets ship with the client; the code does not replace
  them with built-in values.

## 2. What must be true before release

- [ ] A new game reaches victory or defeat in the world campaign.
- [ ] The menu, story scenes, portraits and items show real assets; a missing
      file is caught by a check.
- [x] Character death follows a single contract across all campaigns.
- [x] Saves from previous supported versions open or are rejected with a
      clear message.
- [x] A load/save error does not close the game and does not lose the save.
- [x] The production build has no dependency on legacy modules.
- [x] `venv/bin/python -m pytest -q` is green on a clean install.
- [x] `campaign.content_lint`, `campaign.dialogue.lint`,
      `campaign.narrative_audit --strict` are clean.
- [x] Determinism: two runs with the same seed produce the same snapshot.
- [ ] A launch without network and without user data has been verified.

## 3. Packaging

- Primary path: launch from an unpacked directory with `main.py`.
- Additional path: PyInstaller build (`pyproject.toml`, extra `build`). The
  build includes `configs/`, `assets/`, `campaign/`, `view/` and the root
  modules listed in `py-modules`.
- Clean-install smoke test: main menu → new game → one world day → save →
  load → exit.

## 4. Out of scope

- Network play, server, matchmaking, accounts.
- A background simulation daemon.
- Long soak runs and calibrations — only on a separate owner command.
