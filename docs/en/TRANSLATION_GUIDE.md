# Translation guide (EN copies)

This directory contains English copies of the active Russian documentation.
The Russian originals stay in `docs/` and remain the source of truth for
content decisions.

Rules used by translators:

- Keep code identifiers, commands, file paths, JSON keys and CLI flags
  unchanged.
- Keep fenced code blocks and tables structurally identical; translate only
  prose and table cells that are human-readable.
- Inner links to sibling docs stay bare (`WORLD.md`, `CONTENT.md`) because
  the English copies live in the same `docs/en/` directory.
- Links that leave `docs/en/` gain one `../` level: `../campaign/world.py`
  becomes `../../campaign/world.py`, `../README.md` becomes
  `../../README.md`, `../assets/...` becomes `../../assets/...`.
- Links to historical documents keep pointing at `../history/...` (history
  is intentionally Russian-only).
- Proper names: Ozverin, Agora, Republic, Empire, Cult of Earth, Trade
  Planet, Charter of Agora.
