import importlib
from pathlib import Path


def test_write_log_creates_log_file(tmp_path, monkeypatch):
    task = importlib.import_module("tasks.auto_send_alarm_mail")
    monkeypatch.setattr(task, "PROJECT_ROOT", tmp_path)

    task.write_log("hello test")

    log_file = tmp_path / "logs" / "auto_send_alarm_mail.log"
    assert log_file.exists()
    assert "hello test" in log_file.read_text(encoding="utf-8")


class FakeDisabledDb:
    def __init__(self, db_path):
        self.db_path = db_path

    def get_yesterday_file_date(self):
        return "20260701"

    def get_scheduler(self):
        return (0, "00:00")


class FakeMailService:
    pass


def test_main_skips_when_scheduler_disabled(tmp_path, monkeypatch):
    task = importlib.import_module("tasks.auto_send_alarm_mail")
    monkeypatch.setattr(task, "PROJECT_ROOT", tmp_path)
    monkeypatch.setattr(task, "MailDatabase", FakeDisabledDb)
    monkeypatch.setattr(task, "MailService", FakeMailService)

    task.main()

    log_file = tmp_path / "logs" / "auto_send_alarm_mail.log"
    content = log_file.read_text(encoding="utf-8")
    assert "Start auto send alarm mail" in content
    assert "Skip: Auto mail is disabled." in content
