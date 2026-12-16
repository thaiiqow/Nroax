import json

import pytest
from fastapi.testclient import TestClient

from nroax_core.backends import get_backend
from nroax_core.main import app


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("NROAX_DATA_DIR", str(tmp_path))
    monkeypatch.setenv("NROAX_BACKEND", "stub")
    get_backend.cache_clear()
    with TestClient(app) as c:
        yield c
    get_backend.cache_clear()


def test_health_marks_stub(client):
    data = client.get("/api/v1/health").json()
    assert data["status"] == "ok"
    assert data["model"]["is_stub"] is True


def test_chat_roundtrip_saves_messages(client):
    chat = client.post("/api/v1/chats", json={}).json()
    resp = client.post(f"/api/v1/chats/{chat['id']}/messages", json={"content": "привет"})
    events = [json.loads(l[6:]) for l in resp.text.split("\n\n") if l.startswith("data: ")]
    assert events[-1] == {"done": True}
    saved = client.get(f"/api/v1/chats/{chat['id']}/messages").json()
    assert [m["role"] for m in saved] == ["user", "assistant"]
    assert "Заглушка" in saved[1]["content"]


def test_unknown_chat_404(client):
    assert client.get("/api/v1/chats/999/messages").status_code == 404


def test_settings_whitelist(client):
    assert client.put("/api/v1/settings", json={"values": {"theme": "dark"}}).json() == {"theme": "dark"}
    assert client.put("/api/v1/settings", json={"values": {"evil": "x"}}).status_code == 400


def test_missing_congrie_falls_back_to_stub(client, tmp_path, monkeypatch):
    monkeypatch.setenv("NROAX_BACKEND", "auto")
    monkeypatch.setenv("NROAX_CONGRIE_CKPT", str(tmp_path / "нет-такого.pt"))
    get_backend.cache_clear()
    model = client.get("/api/v1/health").json()["model"]
    assert model["is_stub"] is True
    assert "Congrie не загружена" in model["note"]
