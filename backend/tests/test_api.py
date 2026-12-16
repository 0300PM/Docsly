from __future__ import annotations

import uuid

import pytest
from fastapi.testclient import TestClient

import config
import db
import main
from models import Base, VaultEntryRecord


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("DOCSLY_ASSISTANT_PROVIDER", "custom")
    config.get_settings.cache_clear()
    engine = db.build_engine(f"sqlite+pysqlite:///{tmp_path / 'test.db'}")
    Base.metadata.create_all(engine)
    db.reset_engine(engine)
    with TestClient(main.app) as test_client:
        yield test_client
    engine.dispose()
    config.get_settings.cache_clear()


def auth(client: TestClient) -> dict[str, str]:
    response = client.post(
        "/api/auth/token/", json={"email": "dev@docsly.local", "password": "docsly-dev"}
    )
    assert response.status_code == 200
    return {"authorization": f"Bearer {response.json()['access']}"}


def note_payload(**overrides) -> dict:
    payload = {
        "id": str(uuid.uuid4()),
        "createdAt": "2026-01-01T10:00:00Z",
        "updatedAt": "2026-01-01T10:00:00Z",
        "title": "Test",
        "body": "Treść",
        "tags": ["a"],
        "pinned": False,
        "folder": "Notatki",
    }
    payload.update(overrides)
    return payload


def thread_payload() -> dict:
    return {
        "id": str(uuid.uuid4()),
        "createdAt": "2026-01-01T10:00:00Z",
        "updatedAt": "2026-01-01T10:00:00Z",
        "title": "Nowa rozmowa",
        "model": "docsly-assistant",
    }


def test_health(client: TestClient) -> None:
    assert client.get("/api/health/").json()["database"] == "up"


def test_requires_token(client: TestClient) -> None:
    assert client.get("/api/notes/").status_code == 401


def test_note_lifecycle(client: TestClient) -> None:
    headers = auth(client)
    payload = note_payload()
    created = client.post("/api/notes/", headers=headers, json=payload)
    assert created.status_code == 201
    assert created.json()["title"] == "Test"

    patched = client.patch(f"/api/notes/{payload['id']}/", headers=headers, json={"title": "Zmiana"})
    assert patched.json()["title"] == "Zmiana"
    assert patched.json()["body"] == "Treść"

    listed = client.get("/api/notes/", headers=headers).json()
    assert [item["id"] for item in listed] == [payload["id"]]

    assert client.delete(f"/api/notes/{payload['id']}/", headers=headers).status_code == 204
    assert client.get("/api/notes/", headers=headers).json() == []


def test_invalid_payload_is_rejected(client: TestClient) -> None:
    headers = auth(client)
    payload = note_payload(title="")
    assert client.post("/api/notes/", headers=headers, json=payload).status_code in {400, 422}


def test_vault_secret_is_encrypted(client: TestClient) -> None:
    headers = auth(client)
    entry_id = str(uuid.uuid4())
    response = client.post(
        "/api/vault/",
        headers=headers,
        json={
            "id": entry_id,
            "createdAt": "2026-01-01T10:00:00Z",
            "updatedAt": "2026-01-01T10:00:00Z",
            "service": "GitHub",
            "login": "me",
            "secret": "tajne-haslo",
            "notes": "",
        },
    )
    assert response.status_code == 201
    assert response.json()["secret"] == "tajne-haslo"
    with db.get_session_factory()() as session:
        record = session.get(VaultEntryRecord, uuid.UUID(entry_id))
        assert record is not None
        assert record.secret != "tajne-haslo"


def test_chat_stream_persists_answer(client: TestClient) -> None:
    headers = auth(client)
    thread = client.post("/api/chat/threads/", headers=headers, json=thread_payload()).json()
    stream = client.post(
        f"/api/chat/threads/{thread['id']}/stream/", headers=headers, json={"prompt": "Cześć"}
    )
    assert stream.status_code == 200
    assert "demonstracyjny" in stream.text

    messages = client.get("/api/chat/messages/", headers=headers).json()
    assert [message["role"] for message in messages] == ["user", "assistant"]
    assert messages[0]["threadId"] == thread["id"]
    assert messages[1]["content"]


def test_workspace_rename(client: TestClient) -> None:
    headers = auth(client)
    renamed = client.patch("/api/workspace/", headers=headers, json={"name": "Zespół Core"})
    assert renamed.json()["slug"] == "zespol-core"


def test_pipeline_stage_move(client: TestClient) -> None:
    headers = auth(client)
    item = client.post(
        "/api/crm/pipeline/",
        headers=headers,
        json={
            "id": str(uuid.uuid4()),
            "createdAt": "2026-01-01T10:00:00Z",
            "updatedAt": "2026-01-01T10:00:00Z",
            "title": "Wdrożenie",
            "value": 12000,
            "stage": "discovery",
            "probability": 15,
            "contactId": None,
            "expectedCloseDate": None,
            "notes": "",
        },
    ).json()
    moved = client.post(
        f"/api/crm/pipeline/{item['id']}/stage/",
        headers=headers,
        json={"stage": "won", "probability": 100},
    )
    assert moved.json()["stage"] == "won"
    assert moved.json()["value"] == 12000.0


def test_assistant_config_reports_provider(client: TestClient) -> None:
    headers = auth(client)
    config = client.get("/api/chat/config/", headers=headers).json()
    assert config["provider"] in {"gemma", "gemini", "openai", "custom"}
    assert isinstance(config["configured"], bool)


def test_blank_prompt_is_rejected(client: TestClient) -> None:
    headers = auth(client)
    thread = client.post("/api/chat/threads/", headers=headers, json=thread_payload()).json()
    response = client.post(
        f"/api/chat/threads/{thread['id']}/stream/", headers=headers, json={"prompt": "   "}
    )
    assert response.status_code == 422
    assert client.get("/api/chat/messages/", headers=headers).json() == []
