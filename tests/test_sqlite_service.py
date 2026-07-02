import pandas as pd
import pytest


def sample_import_dataframe():
    return pd.DataFrame([
        {
            "LOTID": "LOT001",
            "File_Date": "20260701",
            "Datetime": "2026-07-01 00:00:01",
            "EQP": "ART0",
            "Handler": "1",
            "ZONE": "A",
            "SLOT": "1",
            "Model": "MDL01",
            "QTY": 10,
            "Fail": 2,
            "SCRAP": "0123:1,0:1",
        },
        {
            "LOTID": "LOT002",
            "File_Date": "20260701",
            "Datetime": "2026-07-01 00:01:01",
            "EQP": "ART0",
            "Handler": "1",
            "ZONE": "B",
            "SLOT": "2",
            "Model": "MDL02",
            "QTY": 20,
            "Fail": 0,
            "SCRAP": "-",
        },
    ])


def test_create_tables_and_headers(sqlite_service_temp_db):
    db = sqlite_service_temp_db

    headers = db.get_headers()

    assert "LOTID" in headers
    assert "File_Date" in headers
    assert "Qty" in headers
    assert "Fail" in headers


def test_parse_scrap_codes_normalizes_zero_and_uses_cache(sqlite_service_temp_db):
    db = sqlite_service_temp_db

    result = db.parse_scrap_codes("0123:2, 0:1, 9999")

    assert result == ["0123", "0000", "9999"]
    assert db.parse_scrap_codes("0123:2, 0:1, 9999") is result


def test_insert_dataframe_updates_master_tables_and_prevents_duplicate_date(sqlite_service_temp_db):
    db = sqlite_service_temp_db
    df = sample_import_dataframe()

    db.insert_dataframe(df)

    assert db.get_distinct_values("EQP") == ["ART0"]
    assert db.get_distinct_values("Handler") == ["1"]
    assert db.get_distinct_values("ZONE") == ["A", "B"]
    assert db.get_distinct_values("SLOT") == ["1", "2"]
    assert db.get_distinct_values("Model") == ["MDL01", "MDL02"]
    assert db.get_distinct_values("File_Date") == ["20260701"]
    assert db.get_scrap_codes() == ["0000", "0123"]

    with pytest.raises(ValueError, match="File_Date"):
        db.insert_dataframe(df)


def test_handler_daily_summary_calculates_yield_for_all_zones(sqlite_service_temp_db):
    db = sqlite_service_temp_db
    db.insert_dataframe(sample_import_dataframe())

    result = db.get_handler_daily_summary("ART0", "1", "20260701")

    assert result[0] == ("A", 10, 8, 2, "80.00%")
    assert result[1] == ("B", 20, 20, 0, "100.00%")
    assert result[2] == ("C", 0, 0, 0, "0.00%")


def test_date_summary_search_and_delete(sqlite_service_temp_db):
    db = sqlite_service_temp_db
    db.insert_dataframe(sample_import_dataframe())

    assert db.is_file_date_exists("20260701") is True
    assert not db.search_date_summary("20260701").empty

    db.delete_dates(["20260701"])

    assert db.is_file_date_exists("20260701") is False
    assert db.get_distinct_values("File_Date") == []
