import sys
from pathlib import Path

import pytest


PROJECT_ROOT = Path(__file__).resolve().parents[1]

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


@pytest.fixture
def temp_mail_db_path(tmp_path):
    return tmp_path / "mail_test.db"


@pytest.fixture
def sqlite_service_temp_db(tmp_path, monkeypatch):
    """
    Tạo SQLiteService dùng database tạm để test không ảnh hưởng database thật.
    """
    import services.sqlite_service as sqlite_module

    temp_db_dir = tmp_path / "database"
    temp_db_dir.mkdir()
    temp_db_path = temp_db_dir / "app.db"

    monkeypatch.setattr(sqlite_module, "DB_DIR", temp_db_dir)
    monkeypatch.setattr(sqlite_module, "DB_PATH", temp_db_path)

    service = sqlite_module.SQLiteService()
    yield service
    service.close()
