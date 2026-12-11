"""Tests for importing archived mandi-price JSON files."""

import json

import pytest

from backend.app.data_ingestion import import_json_prices


def test_load_price_records_reads_array(tmp_path) -> None:
    source = tmp_path / "prices.json"
    expected = [{"commodity": "Wheat", "arrival_date": "07/12/2026"}]
    source.write_text(json.dumps(expected), encoding="utf-8")

    assert import_json_prices.load_price_records(source) == expected


def test_load_price_records_rejects_non_array(tmp_path) -> None:
    source = tmp_path / "prices.json"
    source.write_text(json.dumps({"commodity": "Wheat"}), encoding="utf-8")

    with pytest.raises(ValueError, match="array of price records"):
        import_json_prices.load_price_records(source)


def test_import_price_records_writes_ingestion_log(monkeypatch) -> None:
    records = [{"arrival_date": "07/12/2026"}]
    saved = []
    committed = False

    class FakeSession:
        def add(self, item) -> None:
            saved.append(item)

        def commit(self) -> None:
            nonlocal committed
            committed = True

    monkeypatch.setattr(
        import_json_prices,
        "persist_records",
        lambda db, data: {"inserted": 1, "skipped": 0, "total": len(data)},
    )

    result = import_json_prices.import_price_records(FakeSession(), records)

    assert result == {"inserted": 1, "skipped": 0, "total": 1}
    assert committed
    assert saved[0].source == "mandi_json_import"
    assert saved[0].target_date == "07/12/2026"
    assert saved[0].status == "success"
