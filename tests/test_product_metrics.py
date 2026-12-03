"""Продуктовые метрики выключены по умолчанию и не ходят в сеть."""

import json

from view.support import product_metrics


def test_metrics_disabled_by_default(monkeypatch, tmp_path):
    monkeypatch.delenv("OZVERING_METRICS", raising=False)
    monkeypatch.setenv("OZVERING_DATA_DIR", str(tmp_path))

    assert product_metrics.enabled() is False
    assert product_metrics.record("test") is None
    assert not (tmp_path / "metrics.jsonl").exists()


def test_metrics_append_local_jsonl(monkeypatch, tmp_path):
    monkeypatch.setenv("OZVERING_METRICS", "1")
    monkeypatch.setenv("OZVERING_DATA_DIR", str(tmp_path))

    product_metrics.session_started("view")
    product_metrics.save_loaded(True, "slot")

    lines = (tmp_path / "metrics.jsonl").read_text(
        encoding="utf-8"
    ).splitlines()
    rows = [json.loads(line) for line in lines]
    assert [row["event"] for row in rows] == [
        "session_started",
        "save_loaded",
    ]
    assert rows[0]["mode"] == "view"
    assert rows[1]["ok"] is True


def test_first_decision_is_recorded_once_per_mode(monkeypatch, tmp_path):
    monkeypatch.setenv("OZVERING_METRICS", "1")
    monkeypatch.setenv("OZVERING_DATA_DIR", str(tmp_path))
    monkeypatch.setattr(product_metrics, "_FIRST_DECISION", set())

    product_metrics.first_decision("world")
    product_metrics.first_decision("world")
    product_metrics.first_decision("automata")

    rows = [
        json.loads(line)
        for line in (tmp_path / "metrics.jsonl")
        .read_text(encoding="utf-8")
        .splitlines()
    ]
    first = [row for row in rows if row["event"] == "first_decision"]
    assert [row["mode"] for row in first] == ["world", "automata"]
    assert all(isinstance(row["elapsed_ms"], int) for row in first)


def test_dead_end_is_recorded_once_per_episode(monkeypatch, tmp_path):
    monkeypatch.setenv("OZVERING_METRICS", "1")
    monkeypatch.setenv("OZVERING_DATA_DIR", str(tmp_path))
    monkeypatch.setattr(product_metrics, "_DEAD_END_ACTIVE", set())

    product_metrics.dead_end("world", True)
    product_metrics.dead_end("world", True)
    product_metrics.dead_end("world", False)
    product_metrics.dead_end("world", True)
    product_metrics.dead_end("automata", True)
    product_metrics.dead_end("automata", True)

    rows = [
        json.loads(line)
        for line in (tmp_path / "metrics.jsonl")
        .read_text(encoding="utf-8")
        .splitlines()
    ]
    dead = [row for row in rows if row["event"] == "dead_end"]
    assert [row["mode"] for row in dead] == ["world", "world", "automata"]
