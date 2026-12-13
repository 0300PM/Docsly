from __future__ import annotations

import uuid
from typing import Any

from fastapi import HTTPException, status
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from models import Base, WorkspaceRecord
from security import CurrentUser, decrypt_secret, encrypt_secret


class Collection:
    def __init__(
        self,
        model: type[Base],
        schema: type[BaseModel],
        patch_schema: type[BaseModel] | None = None,
        *,
        secret_field: str | None = None,
        limit: int | None = None,
        order: str = "created_at",
        descending: bool = True,
    ) -> None:
        self.model = model
        self.schema = schema
        self.patch_schema = patch_schema or schema
        self.secret_field = secret_field
        self.limit = limit
        self.order = order
        self.descending = descending

    def order_by(self):
        column = getattr(self.model, self.order)
        return column.desc() if self.descending else column.asc()

    def encrypt(self, payload: dict[str, Any]) -> dict[str, Any]:
        if self.secret_field and self.secret_field in payload:
            return {**payload, self.secret_field: encrypt_secret(payload[self.secret_field] or "")}
        return payload

    def serialise(self, record: Base) -> BaseModel:
        instance = self.schema.model_validate(record)
        if self.secret_field:
            raw = getattr(record, self.secret_field) or ""
            instance = instance.model_copy(update={self.secret_field: decrypt_secret(raw)})
        return instance


def _values(payload: BaseModel, *, exclude_unset: bool) -> dict[str, Any]:
    values = payload.model_dump(exclude_unset=exclude_unset, by_alias=False)
    for field in ("id", "created_at", "updated_at"):
        values.pop(field, None)
    return values


def _apply(record: Any, values: dict[str, Any]) -> None:
    for field, value in values.items():
        if field in {"id", "workspace_id", "created_at", "updated_at"}:
            continue
        setattr(record, field, value)


def list_records(session: Session, collection: Collection, workspace: WorkspaceRecord) -> list[BaseModel]:
    statement = (
        select(collection.model)
        .where(collection.model.workspace_id == workspace.id)
        .order_by(collection.order_by())
    )
    if collection.limit:
        statement = statement.limit(collection.limit)
    return [collection.serialise(record) for record in session.scalars(statement)]


def create_record(
    session: Session, collection: Collection, workspace: WorkspaceRecord, payload: BaseModel
) -> BaseModel:
    values = collection.encrypt(_values(payload, exclude_unset=False))
    if "id" in payload.model_fields_set:
        values["id"] = payload.id
    record = collection.model(workspace_id=workspace.id, **values)
    session.add(record)
    session.commit()
    session.refresh(record)
    return collection.serialise(record)


def update_record(
    session: Session,
    collection: Collection,
    workspace: WorkspaceRecord,
    entity_id: uuid.UUID,
    payload: BaseModel,
) -> BaseModel:
    record = fetch_record(session, collection, workspace, entity_id)
    _apply(record, collection.encrypt(_values(payload, exclude_unset=True)))
    session.commit()
    session.refresh(record)
    return collection.serialise(record)


def fetch_record(
    session: Session, collection: Collection, workspace: WorkspaceRecord, entity_id: uuid.UUID
) -> Any:
    record = session.query(collection.model).filter(
        collection.model.id == entity_id,
        collection.model.workspace_id == workspace.id,
    ).first()
    if record is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Nie znaleziono zasobu.")
    return record


def delete_record(
    session: Session, collection: Collection, workspace: WorkspaceRecord, entity_id: uuid.UUID
) -> None:
    record = fetch_record(session, collection, workspace, entity_id)
    session.delete(record)
    session.commit()
