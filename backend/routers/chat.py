from __future__ import annotations

import json
import logging
import uuid
from collections.abc import AsyncIterator
from datetime import UTC, datetime

import httpx
from fastapi import APIRouter, HTTPException, status
from fastapi.responses import StreamingResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from assistant import PROVIDER_IDS, Provider, build_provider
from config import get_settings
from crud import Collection, create_record, delete_record, list_records, update_record
from db import get_session_factory
from models import ChatMessageRecord, ChatThreadRecord, SnippetRecord
from schemas import (
    AssistantConfig,
    ChatMessage,
    ChatMessagePatch,
    ChatPrompt,
    ChatThread,
    ChatThreadPatch,
    Snippet,
)
from security import CurrentUser, DbSession, resolve_workspace

router = APIRouter(prefix="/api/chat", tags=["chat"])
logger = logging.getLogger("docsly.chat")

SYSTEM_PROMPT = (
    "Jesteś asystentem w przestrzeni roboczej Docsly. Odpowiadaj zwięźle, po polsku, "
    "z naciskiem na praktyczne kroki dla programistów i pracy biurowej."
)
DEMO_PREFIX = "Tryb demonstracyjny. Otrzymano: "

THREADS = Collection(ChatThreadRecord, ChatThread, ChatThreadPatch, order="updated_at")
MESSAGES = Collection(
    ChatMessageRecord, ChatMessage, ChatMessagePatch, order="created_at", descending=False
)
SNIPPETS = Collection(SnippetRecord, Snippet, limit=50)


def active_provider() -> Provider:
    settings = get_settings()
    provider_id = settings.assistant_provider if settings.assistant_provider in PROVIDER_IDS else "custom"
    return build_provider(
        provider_id,
        settings.assistant_provider_url,
        settings.assistant_model,
        settings.assistant_api_key,
    )


def _provider_stream(provider: Provider, history: list[dict[str, str]]) -> AsyncIterator[str]:
    if not provider.configured:
        last = history[-1]["content"] if history else ""
        return _single(f"{DEMO_PREFIX}„{last[:200]}”.")
    return _stream_provider(provider, history)


async def _single(text: str) -> AsyncIterator[str]:
    yield text


async def _stream_provider(
    provider: Provider, history: list[dict[str, str]]
) -> AsyncIterator[str]:
    settings = get_settings()
    payload = {
        "model": provider.model,
        "stream": True,
        "messages": [{"role": "system", "content": SYSTEM_PROMPT}, *history],
    }
    headers = {"authorization": f"Bearer {settings.assistant_api_key}"}
    async with httpx.AsyncClient(timeout=60.0) as client:
        async with client.stream(
            "POST", provider.url, json=payload, headers=headers
        ) as response:
            response.raise_for_status()
            async for line in response.aiter_lines():
                if not line.startswith("data:"):
                    continue
                data = line.removeprefix("data:").strip()
                if data == "[DONE]":
                    break
                try:
                    delta = json.loads(data)["choices"][0]["delta"].get("content", "")
                except (KeyError, IndexError, ValueError):
                    continue
                if delta:
                    yield delta


@router.get("/config/", response_model=AssistantConfig)
def assistant_config(user: CurrentUser) -> AssistantConfig:
    provider = active_provider()
    return AssistantConfig(provider=provider.id, model=provider.model, configured=provider.configured)


@router.get("/threads/", response_model=list[ChatThread])
def list_threads(user: CurrentUser, session: DbSession) -> list[ChatThread]:
    return list_records(session, THREADS, resolve_workspace(session, user))


@router.post("/threads/", response_model=ChatThread, status_code=status.HTTP_201_CREATED)
def create_thread(payload: ChatThread, user: CurrentUser, session: DbSession) -> ChatThread:
    return create_record(session, THREADS, resolve_workspace(session, user), payload)


@router.patch("/threads/{thread_id}/", response_model=ChatThread)
def patch_thread(
    thread_id: str, payload: ChatThreadPatch, user: CurrentUser, session: DbSession
) -> ChatThread:
    return update_record(
        session, THREADS, resolve_workspace(session, user), _uuid(thread_id), payload
    )


@router.delete("/threads/{thread_id}/", status_code=status.HTTP_204_NO_CONTENT)
def delete_thread(thread_id: str, user: CurrentUser, session: DbSession) -> None:
    delete_record(session, THREADS, resolve_workspace(session, user), _uuid(thread_id))


@router.get("/messages/", response_model=list[ChatMessage])
def list_messages(user: CurrentUser, session: DbSession) -> list[ChatMessage]:
    return list_records(session, MESSAGES, resolve_workspace(session, user))


@router.post("/messages/", response_model=ChatMessage, status_code=status.HTTP_201_CREATED)
def create_message(payload: ChatMessage, user: CurrentUser, session: DbSession) -> ChatMessage:
    workspace = resolve_workspace(session, user)
    thread = session.get(ChatThreadRecord, payload.thread_id)
    if thread is None or thread.workspace_id != workspace.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Brak dostępu do rozmowy.")
    return create_record(session, MESSAGES, workspace, payload)


@router.patch("/messages/{message_id}/", response_model=ChatMessage)
def patch_message(
    message_id: str, payload: ChatMessagePatch, user: CurrentUser, session: DbSession
) -> ChatMessage:
    return update_record(
        session, MESSAGES, resolve_workspace(session, user), _uuid(message_id), payload
    )


@router.delete("/messages/{message_id}/", status_code=status.HTTP_204_NO_CONTENT)
def delete_message(message_id: str, user: CurrentUser, session: DbSession) -> None:
    delete_record(session, MESSAGES, resolve_workspace(session, user), _uuid(message_id))


@router.post("/threads/{thread_id}/stream/")
def stream_thread(
    thread_id: str, payload: ChatPrompt, user: CurrentUser, session: DbSession
) -> StreamingResponse:
    workspace = resolve_workspace(session, user)
    thread = session.get(ChatThreadRecord, _uuid(thread_id))
    if thread is None or thread.workspace_id != workspace.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Nie ma takiej rozmowy.")

    prompt = payload.prompt.strip()
    if not prompt:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Puste zapytanie."
        )
    session.add(
        ChatMessageRecord(workspace_id=workspace.id, thread_id=thread.id, role="user", content=prompt)
    )
    assistant = ChatMessageRecord(workspace_id=workspace.id, thread_id=thread.id, role="assistant")
    session.add(assistant)
    if thread.title == "Nowa rozmowa":
        thread.title = prompt[:48]
    session.commit()
    session.refresh(assistant)

    history = _history(session, thread.id)
    provider = active_provider()

    async def generate() -> AsyncIterator[bytes]:
        collected: list[str] = []
        try:
            async for chunk in _provider_stream(provider, history):
                collected.append(chunk)
                yield chunk.encode("utf-8")
        except Exception as error:  # noqa: BLE001 - dostawca modelu jest zewnętrzny
            logger.warning("assistant stream failed: %s", error)
            fallback = "Asystent jest chwilowo niedostępny. Spróbuj ponownie za moment."
            collected.append(fallback)
            yield fallback.encode("utf-8")
        finally:
            _persist_answer(assistant.id, "".join(collected))

    return StreamingResponse(
        generate(),
        media_type="text/plain; charset=utf-8",
        headers={"Cache-Control": "no-store", "X-Accel-Buffering": "no"},
    )


def _persist_answer(message_id: uuid.UUID, content: str) -> None:
    with get_session_factory()() as session:
        message = session.get(ChatMessageRecord, message_id)
        if message is None:
            return
        message.content = content
        message.updated_at = datetime.now(UTC)
        thread = session.get(ChatThreadRecord, message.thread_id)
        if thread is not None:
            thread.updated_at = message.updated_at
        session.commit()


def _history(session: Session, thread_id: uuid.UUID) -> list[dict[str, str]]:
    rows = session.scalars(
        select(ChatMessageRecord)
        .where(ChatMessageRecord.thread_id == thread_id, ChatMessageRecord.content != "")
        .order_by(ChatMessageRecord.created_at.desc())
        .limit(20)
    ).all()
    return [{"role": row.role, "content": row.content} for row in reversed(rows)]


def _uuid(raw: str) -> uuid.UUID:
    try:
        return uuid.UUID(raw)
    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Nieprawidłowy identyfikator."
        ) from error


@router.get("/snippets/", response_model=list[Snippet])
def list_snippets(user: CurrentUser, session: DbSession) -> list[Snippet]:
    return list_records(session, SNIPPETS, resolve_workspace(session, user))


@router.post("/snippets/", response_model=Snippet, status_code=status.HTTP_201_CREATED)
def create_snippet(payload: Snippet, user: CurrentUser, session: DbSession) -> Snippet:
    return create_record(session, SNIPPETS, resolve_workspace(session, user), payload)


@router.delete("/snippets/{snippet_id}/", status_code=status.HTTP_204_NO_CONTENT)
def delete_snippet(snippet_id: str, user: CurrentUser, session: DbSession) -> None:
    delete_record(session, SNIPPETS, resolve_workspace(session, user), _uuid(snippet_id))
