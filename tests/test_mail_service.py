from types import SimpleNamespace

import pytest

from services.mail_service import MailService


class FakeResponse:
    def __init__(self, status_code=200, text=""):
        self.status_code = status_code
        self.text = text
        self.content = text.encode("utf-8")


class FakeSession:
    def __init__(self, post_response=None, send_response=None):
        self.post_response = post_response or FakeResponse()
        self.send_response = send_response or FakeResponse(text="OK")
        self.cookies = SimpleNamespace(set=lambda key, value: None)
        self.last_post = None
        self.last_send = None

    def post(self, url, data, headers, timeout):
        self.last_post = {"url": url, "data": data, "headers": headers, "timeout": timeout}
        return self.post_response

    def prepare_request(self, request):
        return request

    def send(self, prepared, timeout):
        self.last_send = {"prepared": prepared, "timeout": timeout}
        return self.send_response


def test_build_receiver_string():
    service = MailService()

    result = service.build_receiver_string([
        ("E001", "Nguyen Van A"),
        ("E002", "Tran Thi B"),
    ])

    assert result == "TO^E001^Nguyen Van A (E001)|TO^E002^Tran Thi B (E002)"


def test_login_success(monkeypatch):
    response_text = "U001</>EMP001</>Name EN</>ORG01</>Org EN</>x</>x</>x</>x</>Name VN</>Org VN"
    fake_session = FakeSession(post_response=FakeResponse(200, response_text))

    monkeypatch.setattr("services.mail_service.requests.Session", lambda: fake_session)

    service = MailService()
    success, info = service.login("U001", "pw")

    assert success is True
    assert service.is_logged_in is True
    assert info["user_id"] == "U001"
    assert info["emp_no"] == "EMP001"
    assert info["name_vn"] == "Name VN"
    assert fake_session.last_post["data"] == {"STR_LAN": "vn", "CD_USER": "U001", "STR_PASS": "pw"}


def test_login_fails_on_http_error(monkeypatch):
    fake_session = FakeSession(post_response=FakeResponse(500, "server error"))
    monkeypatch.setattr("services.mail_service.requests.Session", lambda: fake_session)

    success, message = MailService().login("U001", "pw")

    assert success is False
    assert message == "HTTP Error"


def test_login_fails_on_invalid_text(monkeypatch):
    fake_session = FakeSession(post_response=FakeResponse(200, "fail"))
    monkeypatch.setattr("services.mail_service.requests.Session", lambda: fake_session)

    success, message = MailService().login("U001", "wrong")

    assert success is False
    assert "wrong username or password" in message


def test_send_mail_requires_login():
    success, message = MailService().send_mail(
        receivers=[("E001", "User")],
        subject="Subject",
        html="<p>Hello</p>",
        text="Hello",
    )

    assert success is False
    assert message == "Please login first."


def test_send_mail_success_after_login_state():
    fake_session = FakeSession(send_response=FakeResponse(200, "SEND_OK"))
    service = MailService()
    service.session = fake_session
    service.user_info = {"user_id": "U001", "name_vn": "Sender VN"}
    service.is_logged_in = True

    success, response_text = service.send_mail(
        receivers=[("E001", "Receiver")],
        subject="Subject",
        html="<p>Hello</p>",
        text="Hello",
    )

    assert success is True
    assert response_text == "SEND_OK"
    assert fake_session.last_send["timeout"] == 20
