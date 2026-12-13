from __future__ import annotations

import base64
import hashlib
import uuid
from datetime import UTC, datetime, timedelta
from typing import Annotated

import bcrypt
import jwt
from cryptography.fernet import Fernet, InvalidToken
from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.orm import Session

from config import get_settings
from db import get_db
from models import UserRecord, WorkspaceRecord

ALGORITHM = "HS256"
bearer = HTTPBearer(auto_error=False)


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verify_password(password: str, password_hash: str) -> bool:
    try:
        return bcrypt.checkpw(password.encode("utf-8"), password_hash.encode("utf-8"))
    except ValueError:
        return False


def create_access_token(user: UserRecord) -> tuple[str, int]:
    settings = get_settings()
    ttl = timedelta(minutes=settings.access_token_ttl_minutes)
    expires_at = datetime.now(UTC) + ttl
    payload = {
        "sub": str(user.id),
        "email": user.email,
        "iat": int(datetime.now(UTC).timestamp()),
        "exp": int(expires_at.timestamp()),
    }
    token = jwt.encode(payload, settings.secret_key, algorithm=ALGORITHM)
    return token, int(ttl.total_seconds())


def decode_token(raw_token: str) -> dict:
    try:
        return jwt.decode(raw_token, get_settings().secret_key, algorithms=[ALGORITHM])
    except jwt.PyJWTError as error:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Nieprawidłowy lub wygasły token.",
            headers={"WWW-Authenticate": "Bearer"},
        ) from error


def _user_from_token(raw_token: str, session: Session) -> UserRecord:
    claims = decode_token(raw_token)
    try:
        user_id = uuid.UUID(str(claims.get("sub")))
    except (ValueError, TypeError) as error:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Nieprawidłowy token."
        ) from error
    user = session.get(UserRecord, user_id)
    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Konto nie istnieje.")
    return user


def current_user(
    request: Request,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
    session: Annotated[Session, Depends(get_db)],
) -> UserRecord:
    token = credentials.credentials if credentials else request.query_params.get("token", "")
    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Wymagane uwierzytelnienie.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return _user_from_token(token, session)


def user_from_websocket_token(raw_token: str, session: Session) -> UserRecord | None:
    if not raw_token:
        return None
    try:
        return _user_from_token(raw_token, session)
    except HTTPException:
        return None


def resolve_workspace(session: Session, user: UserRecord) -> WorkspaceRecord:
    workspace = session.scalars(
        select(WorkspaceRecord).where(WorkspaceRecord.owner_id == user.id)
    ).first()
    if workspace is None:
        workspace = WorkspaceRecord(owner_id=user.id)
        session.add(workspace)
        session.commit()
        session.refresh(workspace)
    return workspace


def _fernet() -> Fernet:
    digest = hashlib.sha256(get_settings().vault_key.encode("utf-8")).digest()
    return Fernet(base64.urlsafe_b64encode(digest))


def encrypt_secret(value: str) -> str:
    return _fernet().encrypt(value.encode("utf-8")).decode("utf-8")


def decrypt_secret(value: str) -> str:
    try:
        return _fernet().decrypt(value.encode("utf-8")).decode("utf-8")
    except (InvalidToken, ValueError):
        return ""


CurrentUser = Annotated[UserRecord, Depends(current_user)]
DbSession = Annotated[Session, Depends(get_db)]
