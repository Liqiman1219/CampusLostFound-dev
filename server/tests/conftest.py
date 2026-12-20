"""pytest 公共夹具：每个用例一份独立的临时 SQLite 库。

作者：李其蔓 2024214355
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import pytest
from fastapi.testclient import TestClient

from server.app import create_app
from server.app.config import Settings
from server.app.models import Admin, Category
from server.app.security import hash_password


@pytest.fixture()
def app(tmp_path):
    settings = Settings(
        database_url=f"sqlite:///{tmp_path / 'test.db'}",
        frontend_dist=str(tmp_path / "no-dist"),
        secret_key="pytest-secret",
    )
    application = create_app(settings)
    db = application.state.SessionLocal()
    for idx, name in enumerate(["证件卡类", "电子设备", "书籍资料", "钥匙锁具", "雨伞水杯", "其他"]):
        db.add(Category(name=name, sort_order=idx))
    db.add(Admin(username="admin", password_hash=hash_password("admin123"), nickname="管理员"))
    db.commit()
    db.close()
    return application


@pytest.fixture()
def client(app):
    return TestClient(app)


def auth(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def register(client, username: str, nickname: str = "测试用户") -> str:
    resp = client.post("/api/auth/register", json={"username": username, "password": "secret123", "nickname": nickname})
    assert resp.status_code == 201, resp.text
    return resp.json()["token"]


def login(client, username: str, password: str) -> str:
    resp = client.post("/api/auth/login", json={"username": username, "password": password})
    assert resp.status_code == 200, resp.text
    return resp.json()["token"]


def new_item(client, token: str, **overrides) -> dict:
    payload = {
        "type": "found",
        "title": "拾到一张校园卡",
        "description": "在图书馆门口捡到",
        "category_id": 1,
        "location": "图书馆",
        "happened_at": "2026-12-18",
    }
    payload.update(overrides)
    resp = client.post("/api/items", json=payload, headers=auth(token))
    assert resp.status_code == 201, resp.text
    return resp.json()
