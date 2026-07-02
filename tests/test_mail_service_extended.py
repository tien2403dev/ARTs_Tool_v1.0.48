from types import SimpleNamespace
from services.mail_service import MailService


class FakeResponse:
    def __init__(self, status_code=200, text=''):
        self.status_code = status_code
        self.text = text
        self.content = text.encode('utf-8')


class FakeSession:
    def __init__(self, post_response=None, send_response=None, send_exc=None):
        self.post_response = post_response or FakeResponse(200, '')
        self.send_response = send_response or FakeResponse(200, 'OK')
        self.send_exc = send_exc
        self.cookies = SimpleNamespace(set=lambda key, value: None)
        self.last_send = None
        self.last_post = None
    def post(self, url, data, headers, timeout):
        self.last_post = data
        return self.post_response
    def prepare_request(self, request):
        return request
    def send(self, prepared, timeout):
        self.last_send = {'prepared': prepared, 'timeout': timeout}
        if self.send_exc:
            raise self.send_exc
        return self.send_response


def test_ensure_login_reuses_existing_session():
    service = MailService()
    service.session = object()
    service.is_logged_in = True
    service.user_info = {'user_id': 'U001'}
    called = {'login': False}
    def fake_login(user_id, password):
        called['login'] = True
        return True, {}
    service.login = fake_login
    ok, info = service.ensure_login('U001', 'pw')
    assert ok is True
    assert called['login'] is False


def test_ensure_login_relogin_when_user_changes():
    service = MailService()
    service.session = object()
    service.is_logged_in = True
    service.user_info = {'user_id': 'OLD'}
    calls = []
    def fake_login(user_id, password):
        calls.append((user_id, password))
        service.is_logged_in = True
        service.user_info = {'user_id': user_id}
        return True, service.user_info
    service.login = fake_login
    ok, info = service.ensure_login('NEW', 'pw')
    assert ok is True
    assert calls == [('NEW', 'pw')]
    assert info['user_id'] == 'NEW'


def test_login_fails_when_empty_user_data(monkeypatch):
    response = '</>EMP001</>Name EN</>ORG01</>Org EN</>x</>x</>x</>x</>Name VN</>Org VN'
    monkeypatch.setattr('services.mail_service.requests.Session', lambda: FakeSession(post_response=FakeResponse(200, response)))
    ok, msg = MailService().login('U001', 'pw')
    assert ok is False
    assert 'empty user data' in msg


def test_send_mail_handles_network_exception():
    service = MailService()
    service.session = FakeSession(send_exc=RuntimeError('network down'))
    service.user_info = {'user_id': 'U001', 'name_vn': 'Sender'}
    service.is_logged_in = True
    ok, msg = service.send_mail([('E001', 'Receiver')], 'Subject', '<p>HTML</p>', 'TEXT')
    assert ok is False
    assert 'network down' in msg


def test_send_mail_payload_contains_subject_html_text_and_receiver():
    fake = FakeSession(send_response=FakeResponse(200, 'OK'))
    service = MailService()
    service.session = fake
    service.user_info = {'user_id': 'U001', 'name_vn': 'Sender VN'}
    service.is_logged_in = True
    ok, msg = service.send_mail([('E001', 'Receiver One')], 'Subject ABC', '<b>HTML</b>', 'Plain text')
    assert ok is True
    prepared = fake.last_send['prepared']
    body = prepared.data.decode('utf-8') if isinstance(prepared.data, bytes) else prepared.data
    assert 'STR_SUBJECT=Subject+ABC' in body
    assert 'STR_HTML=%3Cb%3EHTML%3C%2Fb%3E' in body
    assert 'STR_TEXT=Plain+text' in body
    assert 'TO%5EE001%5EReceiver+One+%28E001%29' in body


def test_clear_session_resets_state():
    service = MailService()
    service.session = object(); service.user_info = {'user_id': 'U001'}; service.cookies = {'a': 'b'}; service.is_logged_in = True
    service.clear_session()
    assert service.session is None
    assert service.user_info is None
    assert service.cookies == {}
    assert service.is_logged_in is False
