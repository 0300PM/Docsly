from __future__ import annotations

import asyncio
import json
import logging
import time
import uuid
from collections.abc import Iterator
from contextlib import asynccontextmanager
from urllib.parse import parse_qs

from fastapi import Depends, FastAPI, HTTPException, Request, WebSocket, WebSocketDisconnect, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from sqlalchemy import select

from config import get_settings
from db import get_engine, get_session_factory
from models import Base, ChatMessageRecord, ChatThreadRecord, UserRecord, WorkspaceRecord
from routers import chat, sandbox, workspace
from schemas import TokenRequest, TokenResponse, User
from security import (
    create_access_token,
    current_user,
    hash_password,
    resolve_workspace,
    user_from_websocket_token,
    verify_password,
)

logger = logging.getLogger("docsly")
BOOTSTRAP_EMAIL = "dev@docsly.local"


def bootstrap(session) -> None:
    settings = get_settings()
    existing = session.scalars(select(UserRecord).limit(1)).first()
    if existing is not None:
        return
    user = UserRecord(
        email=settings.bootstrap_email or BOOTSTRAP_EMAIL,
        name="Deweloper",
        role="owner",
        password_hash=hash_password(settings.bootstrap_password),
    )
    session.add(user)
    session.flush()
    session.add(WorkspaceRecord(owner_id=user.id))
    session.commit()
    logger.info("utworzono konto startowe %s", user.email)


def init_database() -> None:
    engine = get_engine()
    Base.metadata.create_all(engine)
    with get_session_factory()() as session:
        bootstrap(session)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_database()
    yield
    get_engine().dispose()


def create_app() -> FastAPI:
    settings = get_settings()
    logging.basicConfig(
        level=settings.log_level, format="%(asctime)s %(levelname)s %(name)s %(message)s"
    )
    app = FastAPI(
        title="Docsly API",
        version="2.0.0",
        description="Lokalny backend FastAPI + SQLite dla aplikacji desktopowej Docsly.",
        lifespan=lifespan,
        docs_url="/api/docs",
        openapi_url="/api/openapi.json",
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=list(settings.origins),
        allow_credentials=False,
        allow_methods=["*"],
        allow_headers=["*"],
        expose_headers=["content-length"],
    )
    app.add_middleware(GZipMiddleware, minimum_size=1024)
    app.add_middleware(RateLimitMiddleware, limit=settings.user_throttle_per_minute)

    app.include_router(workspace.router)
    app.include_router(chat.router)
    app.include_router(sandbox.router)

    @app.post("/api/auth/token/", response_model=TokenResponse, tags=["auth"])
    def issue_token(payload: TokenRequest, request: Request) -> TokenResponse:
        with get_session_factory()() as session:
            user = session.scalars(select(UserRecord).where(UserRecord.email == payload.email)).first()
            if user is None or not verify_password(payload.password, user.password_hash):
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED, detail="Nieprawidłowe dane logowania."
                )
            token, expires_in = create_access_token(user)
            return TokenResponse(
                access=token, expires_in=expires_in, user=User.model_validate(user)
            )

    @app.get("/api/auth/me/", response_model=User, tags=["auth"])
    def read_me(user=Depends(current_user)) -> User:
        return User.model_validate(user)

    @app.websocket("/ws/presence/")
    async def presence(websocket: WebSocket) -> None:
        user = _socket_user(websocket)
        if user is None:
            await websocket.close(code=4401)
            return
        await websocket.accept()
        await websocket.send_json({"type": "ready", "user": user.email})
        try:
            while True:
                payload = await websocket.receive_json()
                action = payload.get("action")
                if action == "ping":
                    await websocket.send_json({"type": "pong", "at": time.time()})
                elif action == "subscribe":
                    thread_id = payload.get("threadId")
                    owned = await asyncio.to_thread(_owns_thread, user.id, thread_id)
                    await websocket.send_json(
                        {"type": "subscribed", "threadId": thread_id}
                        if owned
                        else {"type": "error", "detail": "Brak dostępu do rozmowy."}
                    )
        except WebSocketDisconnect:
            return

    @app.websocket("/ws/threads/{thread_id}/")
    async def thread_socket(websocket: WebSocket, thread_id: str) -> None:
        user = _socket_user(websocket)
        if user is None or not await asyncio.to_thread(_owns_thread, user.id, thread_id):
            await websocket.close(code=4403)
            return
        await websocket.accept()
        for message in await asyncio.to_thread(_thread_history, thread_id):
            await websocket.send_json({"type": "message", **message})
        try:
            while True:
                payload = await websocket.receive_json()
                content = (payload.get("content") or "").strip()
                if not content:
                    continue
                message = await asyncio.to_thread(_append_message, user.id, thread_id, content)
                await websocket.send_json({"type": "message", **message})
        except WebSocketDisconnect:
            return

    return app


def _socket_user(websocket: WebSocket) -> UserRecord | None:
    token = (parse_qs(websocket.query_params.decode() if hasattr(websocket.query_params, "decode") else str(websocket.query_params)).get("token") or [""])[0]
    with get_session_factory()() as session:
        user = user_from_websocket_token(token, session)
        if user is not None:
            session.expunge(user)
        return user


def _owns_thread(user_id: uuid.UUID, thread_id: str | None) -> bool:
    try:
        parsed = uuid.UUID(thread_id or "")
    except ValueError:
        return False
    with get_session_factory()() as session:
        thread = session.get(ChatThreadRecord, parsed)
        return thread is not None and _owns_workspace(session, user_id, thread.workspace_id)


def _owns_workspace(session, user_id: uuid.UUID, workspace_id: uuid.UUID) -> bool:
    record = session.get(WorkspaceRecord, workspace_id)
    return record is not None and record.owner_id == user_id


def _thread_history(thread_id: str) -> list[dict]:
    with get_session_factory()() as session:
        rows = session.scalars(
            select(ChatMessageRecord)
            .where(ChatMessageRecord.thread_id == uuid.UUID(thread_id))
            .order_by(ChatMessageRecord.created_at)
            .limit(200)
        ).all()
        return [
            {
                "id": str(row.id),
                "role": row.role,
                "content": row.content,
                "createdAt": row.created_at.isoformat().replace("+00:00", "Z"),
            }
            for row in rows
        ]


def _append_message(user_id: uuid.UUID, thread_id: str, content: str) -> dict:
    with get_session_factory()() as session:
        thread = session.get(ChatThreadRecord, uuid.UUID(thread_id))
        if thread is None or not _owns_workspace(session, user_id, thread.workspace_id):
            raise ValueError("Brak dostępu do rozmowy.")
        message = ChatMessageRecord(
            workspace_id=thread.workspace_id, thread_id=thread.id, role="user", content=content
        )
        session.add(message)
        session.commit()
        session.refresh(message)
        return {
            "id": str(message.id),
            "role": message.role,
            "content": message.content,
            "createdAt": message.created_at.isoformat().replace("+00:00", "Z"),
        }


class RateLimitMiddleware:
    def __init__(self, app, limit: int) -> None:
        self.app = app
        self.limit = limit
        self.buckets: dict[str, tuple[float, int]] = {}

    async def __call__(self, scope, receive, send) -> None:
        if scope["type"] != "http" or self.limit <= 0:
            await self.app(scope, receive, send)
            return
        client = scope.get("client") or ("local", 0)
        key = client[0]
        now = time.monotonic()
        window, count = self.buckets.get(key, (now, 0))
        if now - window > 60:
            window, count = now, 0
        if count >= self.limit:
            await self._reject(send)
            return
        self.buckets[key] = (window, count + 1)
        await self.app(scope, receive, send)

    async def _reject(self, send) -> None:
        body = json.dumps({"detail": "Zbyt wiele żądań. Spróbuj za chwilę."}).encode("utf-8")
        await send(
            {
                "type": "http.response.start",
                "status": status.HTTP_429_TOO_MANY_REQUESTS,
                "headers": [
                    (b"content-type", b"application/json"),
                    (b"content-length", str(len(body)).encode()),
                ],
            }
        )
        await send({"type": "http.response.body", "body": body})


app = create_app()


def run() -> Iterator[None]:
    import uvicorn

    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=False)


if __name__ == "__main__":
    run()
