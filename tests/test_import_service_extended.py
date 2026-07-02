import pytest
from services.import_service import get_txt_files_from_folders, get_txt_files_by_date, load_log_date, open_log_file, NoValidLogDataError


def test_get_txt_files_from_folders_is_not_recursive(tmp_path):
    root = tmp_path / 'root'; sub = root / 'sub'
    sub.mkdir(parents=True)
    top = root / 'top.txt'; nested = sub / 'nested.txt'
    top.write_text('top', encoding='utf-8')
    nested.write_text('nested', encoding='utf-8')
    assert get_txt_files_from_folders([str(root)]) == [str(top)]


def test_get_txt_files_by_date_is_recursive_and_case_insensitive_extension(tmp_path):
    root = tmp_path / 'root'; sub = root / 'sub'
    sub.mkdir(parents=True)
    f = sub / '2026-07-01_ART.TXT'
    f.write_text('x', encoding='utf-8')
    assert get_txt_files_by_date(str(root), '2026-07-01') == [str(f)]


def test_open_log_file_raises_for_missing_file(tmp_path):
    with pytest.raises(Exception, match='Cannot read file'):
        open_log_file(str(tmp_path / 'missing.txt'))


def test_load_log_date_raises_clear_warning_when_no_files(tmp_path):
    with pytest.raises(NoValidLogDataError, match='Không tìm thấy dòng log hợp lệ'):
        load_log_date(str(tmp_path), '2026-07-01')


def test_load_log_date_raises_clear_warning_when_all_slot_end_lines_are_malformed(tmp_path):
    root = tmp_path / 'logs'
    root.mkdir()
    (root / '2026-07-01_bad.txt').write_text(
        'FUNCTION=SLOT_END malformed\n',
        encoding='utf-8'
    )

    with pytest.raises(NoValidLogDataError, match='không đúng format SLOT_END'):
        load_log_date(str(root), '2026-07-01')


def test_load_log_date_parses_multiple_valid_rows(tmp_path):
    root = tmp_path / 'logs'; root.mkdir()
    (root / '2026-07-02_sample.txt').write_text(
        'ABC10:00:01] X BCODE=ABCDEFGHIJKLMDL10XX LOTID=LOT010 FUNCTION=SLOT_END X EQPID=ART21 SLOT=5 BIN=123456 X ZONE=C SCRAP=0001:1\n'
        'ABC10:00:02] X BCODE=ABCDEFGHIJKLMDL11XX LOTID=LOT011 FUNCTION=SLOT_END X EQPID=ART22 SLOT=6 BIN=111111 X ZONE=D SCRAP=-\n',
        encoding='utf-8'
    )
    df = load_log_date(str(root), '2026-07-02')
    assert list(df['LOTID']) == ['LOT010', 'LOT011']
    assert list(df['Handler']) == ['1', '2']
    assert list(df['EQP']) == ['ART2', 'ART2']
    assert list(df['Fail']) == [5, 0]
