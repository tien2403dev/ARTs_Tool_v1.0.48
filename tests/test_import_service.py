from pathlib import Path

import pandas as pd

from services.import_service import (
    get_txt_files_from_folders,
    get_txt_files_by_date,
    read_log_file,
    load_log_date,
)


def test_get_txt_files_from_folders_only_returns_txt(tmp_path):
    folder = tmp_path / "logs"
    folder.mkdir()
    txt_file = folder / "2026-07-01_log.txt"
    csv_file = folder / "data.csv"
    txt_file.write_text("hello", encoding="utf-8")
    csv_file.write_text("ignore", encoding="utf-8")

    result = get_txt_files_from_folders([str(folder)])

    assert result == [str(txt_file)]


def test_get_txt_files_by_date_filters_nested_txt_files(tmp_path):
    root = tmp_path / "root"
    sub = root / "sub"
    sub.mkdir(parents=True)

    wanted = sub / "2026-07-01_machine.txt"
    other_date = sub / "2026-07-02_machine.txt"
    not_txt = sub / "2026-07-01_machine.csv"

    wanted.write_text("ok", encoding="utf-8")
    other_date.write_text("no", encoding="utf-8")
    not_txt.write_text("no", encoding="utf-8")

    result = get_txt_files_by_date(str(root), "2026-07-01")

    assert result == [str(wanted)]


def test_read_log_file_supports_non_utf8_file(tmp_path):
    file_path = tmp_path / "korean_log.txt"
    expected = "ABC 한글\n"
    file_path.write_bytes(expected.encode("cp949"))

    lines = read_log_file(str(file_path))

    assert lines == [expected]


def test_load_log_date_parses_slot_end_lines(tmp_path):
    root = tmp_path / "logs"
    root.mkdir()
    log_file = root / "2026-07-01_sample.txt"

    # Hàm parser lấy dữ liệu theo vị trí parts[index], vì vậy dòng test cần đúng thứ tự token.
    log_file.write_text(
        "ABC00:00:01] X BCODE=ABCDEFGHIJKLMDL01XX LOTID=LOT001 "
        "FUNCTION=SLOT_END X EQPID=ART01 SLOT=12 BIN=112234 X ZONE=A SCRAP=0123:1,0:1\n"
        "ABC00:00:02] X BCODE=IGNORE LOTID=LOT002 FUNCTION=OTHER X EQPID=ART01 SLOT=12 BIN=111 X ZONE=A SCRAP=-\n",
        encoding="utf-8",
    )

    df = load_log_date(str(root), "2026-07-01")

    assert len(df) == 1
    row = df.iloc[0]
    assert row["LOTID"] == "LOT001"
    assert row["File_Date"] == "20260701"
    assert row["EQPID"] == "ART01"
    assert row["EQP"] == "ART0"
    assert row["Handler"] == "1"
    assert row["ZONE"] == "A"
    assert row["SLOT"] == "12"
    assert row["QTY"] == 6
    assert row["Fail"] == 4
    assert row["Model"] == "MDL01"
