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
