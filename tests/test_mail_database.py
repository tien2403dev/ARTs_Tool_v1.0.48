import sqlite3

from services.mail_database import MailDatabase


def test_mail_database_creates_default_scheduler_and_template(temp_mail_db_path):
    db = MailDatabase(str(temp_mail_db_path))

    assert db.get_scheduler() == (0, "09:00")

    template = db.get_active_template()
    assert template["template_name"] == "DEFAULT"
    assert template["subject"] == "Slot Error Report"


def test_sender_crud_and_enable_only_one_sender(temp_mail_db_path):
    db = MailDatabase(str(temp_mail_db_path))
    db.add_sender("U001", "Sender One", "pw1")
    db.add_sender("U002", "Sender Two", "pw2")

    senders = db.get_senders()
    assert len(senders) == 2

    first_id = senders[0][0]
    second_id = senders[1][0]

    db.update_sender(first_id, "U001X", "Sender Updated", "new_pw")
    assert db.get_sender_by_id(first_id) == (first_id, "U001X", "Sender Updated", "new_pw")

    db.update_sender_enable(first_id, 1)
    assert db.get_enable_sender() == ("U001X", "Sender Updated", "new_pw")

    db.reset_all_senders()
    db.update_sender_enable(second_id, 1)
    assert db.get_enable_sender() == ("U002", "Sender Two", "pw2")

    db.delete_sender(first_id)
    assert len(db.get_senders()) == 1


def test_receiver_crud_and_enabled_receivers(temp_mail_db_path):
    db = MailDatabase(str(temp_mail_db_path))
    db.add_receiver("E001", "User One", "QA")
    db.add_receiver("E002", "User Two", "PE")

    receivers = db.get_receivers()
    first_id = receivers[0][0]
    second_id = receivers[1][0]

    db.update_receiver(first_id, "E001X", "User Updated", "PD")
    assert db.get_receiver_by_id(first_id) == (first_id, "E001X", "User Updated", "PD", 0)

    db.update_receiver_enable(first_id, 1)
    db.update_receiver_enable(second_id, 1)
    assert db.get_enable_receivers() == [("E001X", "User Updated"), ("E002", "User Two")]

    db.reset_all_receivers()
    assert db.get_enable_receivers() == []

    db.delete_receiver(second_id)
    assert len(db.get_receivers()) == 1


def test_scheduler_update_and_mail_history(temp_mail_db_path):
    db = MailDatabase(str(temp_mail_db_path))

    db.update_scheduler(1, "00:30")
    assert db.get_scheduler() == (1, "00:30")

    db.insert_history(
        sender="Sender(U001)",
        receiver="Receiver(E001)",
        result="Success",
        detail="ok",
        file_date="20260701",
    )

    assert db.is_alarm_mail_sent("20260701") is True
    assert db.is_alarm_mail_sent("20260702") is False

    history = db.get_history()
    assert len(history) == 1
    assert history[0][1] == "20260701"
    assert history[0][3] == "Sender(U001)"
    assert history[0][5] == "Success"


def test_template_rendering_and_active_template(temp_mail_db_path):
    db = MailDatabase(str(temp_mail_db_path))
    db.create_template("ALARM", "Alarm Subject", "Hello", "Thanks")

    template = db.get_active_template()
    assert template["template_name"] == "ALARM"
    assert template["subject"] == "Alarm Subject"

    html = db.render_email(template, "<p>Body</p>")

    assert "Hello" in html
    assert "<p>Body</p>" in html
    assert "Thanks" in html


def test_build_alarm_email_for_send_returns_none_when_no_alarm_data(temp_mail_db_path):
    db = MailDatabase(str(temp_mail_db_path))

    # MailDatabase không tạo bảng alarm_summary/fail_history, nên tạo tối thiểu cho test email build.
    conn = sqlite3.connect(str(temp_mail_db_path))
    cur = conn.cursor()
    cur.execute("CREATE TABLE IF NOT EXISTS alarm_summary (DATE TEXT, EQP TEXT, HANDLER TEXT, ZONE TEXT, SLOT TEXT, START_TIME TEXT, END_TIME TEXT, COUNT_FAIL INTEGER)")
    cur.execute("CREATE TABLE IF NOT EXISTS fail_history (File_Date TEXT, Datetime TEXT, EQP TEXT, Handler TEXT, ZONE TEXT, SLOT TEXT, Model TEXT, LOTID TEXT, SCRAP TEXT, Fail INTEGER)")
    conn.commit()
    conn.close()

    assert db.build_alarm_email_for_send("20260701") is None
