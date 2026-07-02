import pandas as pd
import pytest


def rich_import_dataframe():
    rows = [
        dict(LOTID='LOT001', File_Date='20260701', Datetime='2026-07-01 08:00:01', EQP='ART0', Handler='1', ZONE='A', SLOT='1', Model='MDL01', QTY=10, Fail=2, SCRAP='0123:1,0:1'),
        dict(LOTID='LOT002', File_Date='20260701', Datetime='2026-07-01 08:01:01', EQP='ART0', Handler='1', ZONE='A', SLOT='2', Model='MDL01', QTY=20, Fail=0, SCRAP='-'),
        dict(LOTID='LOT003', File_Date='20260701', Datetime='2026-07-01 08:02:01', EQP='ART0', Handler='2', ZONE='B', SLOT='1', Model='MDL02', QTY=30, Fail=3, SCRAP='0456:2'),
        dict(LOTID='LOT004', File_Date='20260702', Datetime='2026-07-02 09:00:01', EQP='ART0', Handler='1', ZONE='A', SLOT='1', Model='MDL01', QTY=40, Fail=4, SCRAP='0123:1'),
        dict(LOTID='LOT005', File_Date='20260702', Datetime='2026-07-02 09:01:01', EQP='ART1', Handler='1', ZONE='C', SLOT='3', Model='MDL03', QTY=50, Fail=5, SCRAP='0789:1'),
    ]
    return pd.DataFrame(rows)


@pytest.fixture
def populated_db(sqlite_service_temp_db):
    sqlite_service_temp_db.insert_dataframe(rich_import_dataframe())
    return sqlite_service_temp_db


def test_get_distinct_values_are_sorted_and_date_range_is_inclusive(populated_db):
    db = populated_db
    assert db.get_distinct_values('EQP') == ['ART0', 'ART1']
    assert db.get_distinct_values('SLOT') == ['1', '2', '3']
    assert db.get_dates_in_range('20260701', '20260702') == ['20260701', '20260702']
    assert db.get_dates_in_range('20260703', '20260704') == []


def test_monthly_handler_summary_calculates_all_zones(populated_db):
    rows = populated_db.get_handler_monthly_summary('ART0', '1', '20260701', '20260702')
    assert rows[0] == ('A', 70, 64, 6, '91.43%')
    assert rows[1] == ('B', 0, 0, 0, '0.00%')
    assert len(rows) == 6


def test_summary_data_counts_scrap_codes_from_fail_history(populated_db):
    rows = populated_db.get_summary_data('ART0', '20260701', '20260702')
    assert len(rows) == 2
    assert rows[0][:5] == ['20260701', 60, 55, 5, '91.67%']
    headers = populated_db.get_summary_headers()
    assert headers[:5] == ['Date', 'In', 'Out', 'Fail', 'Cum Yield']
    assert '0123' in headers and '0456' in headers


def test_handler_summary_data_limits_to_selected_handler(populated_db):
    rows = populated_db.get_handler_summary_data('ART0', '1', '20260701', '20260702')
    assert [row[0] for row in rows] == ['20260701', '20260702']
    assert rows[0][:5] == ['20260701', 30, 28, 2, '93.33%']
    assert rows[1][:5] == ['20260702', 40, 36, 4, '90.00%']


def test_monthly_and_daily_eqp_summary_include_total_row(populated_db):
    monthly = populated_db.get_monthly_eqp_summary('20260701', '20260702')
    daily = populated_db.get_daily_eqp_summary('20260701')
    assert monthly[-1][0] == 'Total'
    assert monthly[-1][1:4] == [150, 136, 14]
    assert daily[-1][0] == 'Total'
    assert daily[-1][1:4] == [60, 55, 5]


def test_slot_summary_table_and_chart_data(populated_db):
    summary = populated_db.get_slot_summary('ART0', '1', 'A', date_from='20260701', date_to='20260702')
    assert summary[1] == {'qty': 50, 'pass': 44, 'fail': 6, 'yield': 88.0, 'ppm': 120000}
    table = populated_db.get_slot_table_data('ART0', '1', 'A', date_from='20260701', date_to='20260702')
    assert table[0][1] == 50
    assert table[2][1] == 6
    slots, fails, yields = populated_db.get_slot_chart_data('ART0', '1', 'A', date_from='20260701', date_to='20260702')
    assert len(slots) == 48
    assert fails[0] == 6
    assert yields[0] == 88.0


def test_slot_headers_are_1_to_48(populated_db):
    headers = populated_db.get_slot_headers()
    assert headers[0] == 'Slot'
    assert headers[1] == '1'
    assert headers[-1] == '48'
    assert len(headers) == 49


def test_insert_dataframe_rolls_back_when_required_column_missing(sqlite_service_temp_db):
    bad_df = rich_import_dataframe().drop(columns=['SCRAP'])
    with pytest.raises(Exception):
        sqlite_service_temp_db.insert_dataframe(bad_df)
    cur = sqlite_service_temp_db.conn.cursor()
    cur.execute('SELECT COUNT(*) FROM data')
    assert cur.fetchone()[0] == 0


def test_delete_multiple_dates_keeps_other_dates(populated_db):
    populated_db.delete_dates(['20260701'])
    assert populated_db.is_file_date_exists('20260701') is False
    assert populated_db.is_file_date_exists('20260702') is True
    assert populated_db.get_distinct_values('File_Date') == ['20260702']


def test_get_all_data_returns_inserted_rows(populated_db):
    rows = populated_db.get_all_data()
    assert len(rows) == 5
    assert rows[0][1] == 'LOT001'
    assert rows[0][4] == 'ART0'
