import importlib


class FakeDbNoDate:
    def __init__(self, db_path): pass
    def get_yesterday_file_date(self): return '20260701'
    def get_scheduler(self): return (1, '09:00')
    def is_alarm_mail_sent(self, file_date): return False
    def get_enable_sender(self): return ('U001', 'Sender', 'pw')
    def get_enable_receivers(self): return [('E001', 'Receiver')]
    def build_alarm_email_for_send(self, file_date): return None


class FakeDbAlreadySent(FakeDbNoDate):
    def is_alarm_mail_sent(self, file_date): return True


class FakeDbFullFlow(FakeDbNoDate):
    inserted = []
    def build_alarm_email_for_send(self, file_date): return {'subject': 'Alarm', 'html': '<p>Alarm</p>', 'text': 'Alarm'}
    def insert_history(self, sender, receiver, result, detail='', file_date=''):
        self.__class__.inserted.append((sender, receiver, result, detail, file_date))


class FakeMailServiceLoginFail:
    def ensure_login(self, user_id, password): return False, 'bad login'


class FakeMailServiceSendOk:
    def ensure_login(self, user_id, password): return True, {'user_id': user_id}
    def send_mail(self, receivers, subject, html, text): return True, 'OK'


class FakeMailServiceSendFail(FakeMailServiceSendOk):
    def send_mail(self, receivers, subject, html, text): return False, 'SMTP error'


def read_log(tmp_path):
    return (tmp_path / 'logs' / 'auto_send_alarm_mail.log').read_text(encoding='utf-8')


def test_main_skips_when_email_content_is_empty(tmp_path, monkeypatch):
    task = importlib.import_module('tasks.auto_send_alarm_mail')
    monkeypatch.setattr(task, 'PROJECT_ROOT', tmp_path)
    monkeypatch.setattr(task, 'MailDatabase', FakeDbNoDate)
    monkeypatch.setattr(task, 'MailService', FakeMailServiceSendOk)
    task.main()
    assert 'No data: No slot fail from 3 consecutive times' in read_log(tmp_path)


def test_main_skips_when_alarm_already_sent(tmp_path, monkeypatch):
    task = importlib.import_module('tasks.auto_send_alarm_mail')
    monkeypatch.setattr(task, 'PROJECT_ROOT', tmp_path)
    monkeypatch.setattr(task, 'MailDatabase', FakeDbAlreadySent)
    monkeypatch.setattr(task, 'MailService', FakeMailServiceSendOk)
    task.main()
    assert 'already sent' in read_log(tmp_path)


def test_main_records_failed_login_history(tmp_path, monkeypatch):
    task = importlib.import_module('tasks.auto_send_alarm_mail')
    FakeDbFullFlow.inserted = []
    monkeypatch.setattr(task, 'PROJECT_ROOT', tmp_path)
    monkeypatch.setattr(task, 'MailDatabase', FakeDbFullFlow)
    monkeypatch.setattr(task, 'MailService', FakeMailServiceLoginFail)
    task.main()
    assert FakeDbFullFlow.inserted[-1][2] == 'Failed'
    assert FakeDbFullFlow.inserted[-1][3] == 'bad login'


def test_main_records_success_history(tmp_path, monkeypatch):
    task = importlib.import_module('tasks.auto_send_alarm_mail')
    FakeDbFullFlow.inserted = []
    monkeypatch.setattr(task, 'PROJECT_ROOT', tmp_path)
    monkeypatch.setattr(task, 'MailDatabase', FakeDbFullFlow)
    monkeypatch.setattr(task, 'MailService', FakeMailServiceSendOk)
    task.main()
    assert FakeDbFullFlow.inserted[-1][2] == 'Success'
    assert FakeDbFullFlow.inserted[-1][4] == '20260701'


def test_main_records_send_failure_history(tmp_path, monkeypatch):
    task = importlib.import_module('tasks.auto_send_alarm_mail')
    FakeDbFullFlow.inserted = []
    monkeypatch.setattr(task, 'PROJECT_ROOT', tmp_path)
    monkeypatch.setattr(task, 'MailDatabase', FakeDbFullFlow)
    monkeypatch.setattr(task, 'MailService', FakeMailServiceSendFail)
    task.main()
    assert FakeDbFullFlow.inserted[-1][2] == 'Failed'
    assert 'SMTP error' in FakeDbFullFlow.inserted[-1][3]
