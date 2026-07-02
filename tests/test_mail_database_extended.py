import sqlite3
from services.mail_database import MailDatabase


def create_alarm_tables(db_path):
    conn = sqlite3.connect(str(db_path))
    cur = conn.cursor()
    cur.execute("""CREATE TABLE IF NOT EXISTS alarm_summary (
        DATE TEXT, EQP TEXT, HANDLER TEXT, ZONE TEXT, SLOT TEXT,
        START_TIME TEXT, END_TIME TEXT, COUNT_FAIL INTEGER,
        SCRAP_CODE TEXT, MODEL_LIST TEXT, LOT_ID_LIST TEXT
    )""")
    cur.execute("""CREATE TABLE IF NOT EXISTS fail_history (
        File_Date TEXT, Datetime TEXT, EQP TEXT, Handler TEXT, ZONE TEXT, SLOT TEXT,
        Model TEXT, LOTID TEXT, SCRAP TEXT, Fail INTEGER
    )""")
    conn.commit()
    conn.close()


def test_update_sender_without_password_preserves_password(temp_mail_db_path):
    db = MailDatabase(str(temp_mail_db_path))
    db.add_sender('U001', 'Old Name', 'secret')
    sender_id = db.get_senders()[0][0]
    db.update_sender(sender_id, 'U001X', 'New Name')
    assert db.get_sender_by_id(sender_id) == (sender_id, 'U001X', 'New Name', 'secret')


def test_delete_missing_sender_receiver_does_not_crash(temp_mail_db_path):
    db = MailDatabase(str(temp_mail_db_path))
    db.delete_sender(999)
    db.delete_receiver(999)
    assert db.get_senders() == []
    assert db.get_receivers() == []


def test_history_success_only_counts_as_sent(temp_mail_db_path):
    db = MailDatabase(str(temp_mail_db_path))
    db.insert_history('s', 'r', 'Failed', 'network', '20260701')
    assert db.is_alarm_mail_sent('20260701') is False
    db.insert_history('s', 'r', 'Success', 'ok', '20260701')
    assert db.is_alarm_mail_sent('20260701') is True
    history = db.get_history()
    assert history[0][5] == 'Success'
    assert history[1][5] == 'Failed'


def test_template_switch_and_update(temp_mail_db_path):
    db = MailDatabase(str(temp_mail_db_path))
    default = db.get_active_template()
    db.create_template('T2', 'Subject 2', 'Heading 2', 'Closing 2')
    t2 = db.get_active_template()
    assert t2['template_name'] == 'T2'
    db.update_template(t2['id'], 'Subject Updated', 'Heading Updated', 'Closing Updated')
    assert db.get_active_template()['subject'] == 'Subject Updated'
    db.set_active_template(default['id'])
    assert db.get_active_template()['template_name'] == 'DEFAULT'


def test_format_file_date_invalid_value_is_returned_as_is(temp_mail_db_path):
    db = MailDatabase(str(temp_mail_db_path))
    assert db.format_file_date('20260701') == '01/07/2026'
    assert db.format_file_date('not-date') == 'not-date'


def test_alarm_slots_filter_count_fail_at_least_three(temp_mail_db_path):
    create_alarm_tables(temp_mail_db_path)
    db = MailDatabase(str(temp_mail_db_path))
    conn = sqlite3.connect(str(temp_mail_db_path))
    cur = conn.cursor()
    cur.execute("INSERT INTO alarm_summary(DATE, EQP, HANDLER, ZONE, SLOT, START_TIME, END_TIME, COUNT_FAIL) VALUES(?,?,?,?,?,?,?,?)", ('20260701', 'ART0', '1', 'A', '1', '08:00', '08:02', 3))
    cur.execute("INSERT INTO alarm_summary(DATE, EQP, HANDLER, ZONE, SLOT, START_TIME, END_TIME, COUNT_FAIL) VALUES(?,?,?,?,?,?,?,?)", ('20260701', 'ART0', '1', 'A', '2', '08:00', '08:01', 2))
    conn.commit(); conn.close()
    rows = db.get_alarm_slots_for_mail('20260701')
    assert len(rows) == 1
    assert rows[0][4] == '1'


def test_build_alarm_email_for_send_contains_alarm_and_escapes_html(temp_mail_db_path):
    create_alarm_tables(temp_mail_db_path)
    db = MailDatabase(str(temp_mail_db_path))
    db.create_template('ALARM', 'Alarm', '<b>Head</b>', 'Close')
    conn = sqlite3.connect(str(temp_mail_db_path))
    cur = conn.cursor()
    cur.execute("INSERT INTO alarm_summary(DATE, EQP, HANDLER, ZONE, SLOT, START_TIME, END_TIME, COUNT_FAIL) VALUES(?,?,?,?,?,?,?,?)", ('20260701', 'ART<0>', '1', 'A', '1', '08:00', '08:02', 3))
    cur.execute("INSERT INTO fail_history(File_Date, Datetime, EQP, Handler, ZONE, SLOT, Model, LOTID, SCRAP, Fail) VALUES(?,?,?,?,?,?,?,?,?,?)", ('20260701', '2026-07-01 08:00:01', 'ART<0>', '1', 'A', '1', 'M1', 'LOT<1>', '0123:1', 1))
    conn.commit(); conn.close()
    email = db.build_alarm_email_for_send('20260701')
    assert email['subject'] == 'Alarm'
    assert 'ART&lt;0&gt;' in email['html']
    assert 'LOT&lt;1&gt;' in email['html']
    assert '<b>Head</b>' in email['html']


def test_build_alarm_email_preview_returns_body_not_wrapped_template(temp_mail_db_path):
    create_alarm_tables(temp_mail_db_path)
    db = MailDatabase(str(temp_mail_db_path))
    conn = sqlite3.connect(str(temp_mail_db_path))
    conn.execute("INSERT INTO alarm_summary(DATE, EQP, HANDLER, ZONE, SLOT, START_TIME, END_TIME, COUNT_FAIL) VALUES(?,?,?,?,?,?,?,?)", ('20260701', 'ART0', '1', 'A', '1', '08:00', '08:02', 3))
    conn.commit(); conn.close()
    preview = db.build_alarm_email_for_preview('20260701')
    assert preview['subject'] == 'Slot Error Report'
    assert 'Danh sách slot lỗi' in preview['html']
