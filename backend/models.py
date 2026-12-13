from __future__ import annotations

import json
import uuid
from datetime import UTC, date, datetime
from decimal import Decimal

from sqlalchemy import (
    Boolean,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
    TypeDecorator,
    Uuid,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


def utcnow() -> datetime:
    return datetime.now(UTC)


class UTCDateTime(TypeDecorator):
    impl = DateTime
    cache_ok = True

    def process_bind_param(self, value: datetime | None, dialect) -> datetime | None:
        if value is None:
            return None
        return value.astimezone(UTC).replace(tzinfo=None) if value.tzinfo else value

    def process_result_value(self, value: datetime | None, dialect) -> datetime | None:
        return value.replace(tzinfo=UTC) if value is not None else None


class JSONList(TypeDecorator):
    impl = Text
    cache_ok = True

    def process_bind_param(self, value: list[str] | None, dialect) -> str:
        return json.dumps(value or [], ensure_ascii=False)

    def process_result_value(self, value: str | None, dialect) -> list[str]:
        if not value:
            return []
        try:
            parsed = json.loads(value)
        except ValueError:
            return []
        return [str(item) for item in parsed] if isinstance(parsed, list) else []


class Base(DeclarativeBase):
    pass


class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        UTCDateTime, default=utcnow, onupdate=utcnow, nullable=False
    )


class UserRecord(Base):
    __tablename__ = "users"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    email: Mapped[str] = mapped_column(String(254), unique=True, index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(120), default="Deweloper", nullable=False)
    role: Mapped[str] = mapped_column(String(32), default="owner", nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow, nullable=False)

    workspaces: Mapped[list[WorkspaceRecord]] = relationship(
        back_populates="owner", cascade="all, delete-orphan", lazy="selectin"
    )


class WorkspaceRecord(Base):
    __tablename__ = "workspaces"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    owner_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    name: Mapped[str] = mapped_column(String(120), default="Moja przestrzeń", nullable=False)
    slug: Mapped[str] = mapped_column(String(120), default="moja-przestrzen", nullable=False)
    plan: Mapped[str] = mapped_column(String(16), default="free", nullable=False)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow, nullable=False)

    owner: Mapped[UserRecord] = relationship(back_populates="workspaces")


class OwnedMixin(TimestampMixin):
    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    workspace_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("workspaces.id", ondelete="CASCADE"), index=True, nullable=False
    )


class NoteRecord(OwnedMixin, Base):
    __tablename__ = "notes"

    title: Mapped[str] = mapped_column(String(200), default="Bez tytułu", nullable=False)
    body: Mapped[str] = mapped_column(Text, default="", nullable=False)
    tags: Mapped[list[str]] = mapped_column(JSONList, default=list, nullable=False)
    pinned: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    folder: Mapped[str] = mapped_column(String(80), default="Notatki", nullable=False)


class DocumentRecord(OwnedMixin, Base):
    __tablename__ = "documents"

    name: Mapped[str] = mapped_column(String(200), nullable=False)
    kind: Mapped[str] = mapped_column(String(16), default="doc", nullable=False)
    folder: Mapped[str] = mapped_column(String(80), default="Dokumenty", nullable=False)
    content: Mapped[str] = mapped_column(Text, default="", nullable=False)
    size: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    shared: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)


class ContactRecord(OwnedMixin, Base):
    __tablename__ = "contacts"

    name: Mapped[str] = mapped_column(String(160), nullable=False)
    email: Mapped[str] = mapped_column(String(254), default="", nullable=False)
    phone: Mapped[str] = mapped_column(String(40), default="", nullable=False)
    organization: Mapped[str] = mapped_column(String(160), default="", nullable=False)
    role: Mapped[str] = mapped_column(String(120), default="", nullable=False)
    status: Mapped[str] = mapped_column(String(8), default="warm", nullable=False)
    value: Mapped[Decimal] = mapped_column(Numeric(12, 2), default=Decimal("0"), nullable=False)
    source: Mapped[str] = mapped_column(String(80), default="", nullable=False)
    last_contact: Mapped[datetime | None] = mapped_column(UTCDateTime, nullable=True)
    notes: Mapped[str] = mapped_column(Text, default="", nullable=False)


class OrganizationRecord(OwnedMixin, Base):
    __tablename__ = "organizations"

    name: Mapped[str] = mapped_column(String(160), nullable=False)
    category: Mapped[str] = mapped_column(String(80), default="", nullable=False)
    size: Mapped[str] = mapped_column(String(40), default="", nullable=False)
    website: Mapped[str] = mapped_column(String(200), default="", nullable=False)


class PipelineItemRecord(OwnedMixin, Base):
    __tablename__ = "pipeline_items"

    title: Mapped[str] = mapped_column(String(200), nullable=False)
    value: Mapped[Decimal] = mapped_column(Numeric(12, 2), default=Decimal("0"), nullable=False)
    stage: Mapped[str] = mapped_column(String(16), default="discovery", nullable=False)
    probability: Mapped[int] = mapped_column(Integer, default=15, nullable=False)
    contact_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("contacts.id", ondelete="SET NULL"), nullable=True
    )
    expected_close_date: Mapped[datetime | None] = mapped_column(UTCDateTime, nullable=True)
    notes: Mapped[str] = mapped_column(Text, default="", nullable=False)


class TaskRecord(OwnedMixin, Base):
    __tablename__ = "tasks"

    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)
    priority: Mapped[str] = mapped_column(String(8), default="medium", nullable=False)
    status: Mapped[str] = mapped_column(String(16), default="pending", nullable=False)
    tags: Mapped[list[str]] = mapped_column(JSONList, default=list, nullable=False)
    due_date: Mapped[datetime | None] = mapped_column(UTCDateTime, nullable=True)


class TransactionRecord(OwnedMixin, Base):
    __tablename__ = "transactions"

    date: Mapped[date] = mapped_column(Date, nullable=False)
    type: Mapped[str] = mapped_column(String(8), default="expense", nullable=False)
    account: Mapped[str] = mapped_column(String(80), default="Firmowe", nullable=False)
    category: Mapped[str] = mapped_column(String(80), default="Inne", nullable=False)
    amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), default=Decimal("0"), nullable=False)
    note: Mapped[str] = mapped_column(Text, default="", nullable=False)


class VaultEntryRecord(OwnedMixin, Base):
    __tablename__ = "vault_entries"

    service: Mapped[str] = mapped_column(String(160), nullable=False)
    login: Mapped[str] = mapped_column(String(200), default="", nullable=False)
    secret: Mapped[str] = mapped_column(Text, default="", nullable=False)
    notes: Mapped[str] = mapped_column(Text, default="", nullable=False)


class InboxMessageRecord(OwnedMixin, Base):
    __tablename__ = "inbox_messages"

    subject: Mapped[str] = mapped_column(String(240), nullable=False)
    sender: Mapped[str] = mapped_column(String(160), nullable=False)
    preview: Mapped[str] = mapped_column(Text, default="", nullable=False)
    body: Mapped[str] = mapped_column(Text, default="", nullable=False)
    read: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    starred: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    received_at: Mapped[datetime | None] = mapped_column(UTCDateTime, nullable=True)


class ActivityEntryRecord(OwnedMixin, Base):
    __tablename__ = "activity_entries"

    type: Mapped[str] = mapped_column(String(16), default="note", nullable=False)
    title: Mapped[str] = mapped_column(String(240), nullable=False)
    detail: Mapped[str] = mapped_column(Text, default="", nullable=False)
    actor: Mapped[str] = mapped_column(String(120), default="Ty", nullable=False)


class ChatThreadRecord(OwnedMixin, Base):
    __tablename__ = "chat_threads"

    title: Mapped[str] = mapped_column(String(200), default="Nowa rozmowa", nullable=False)
    model: Mapped[str] = mapped_column(String(80), default="docsly-assistant", nullable=False)


class ChatMessageRecord(OwnedMixin, Base):
    __tablename__ = "chat_messages"

    thread_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("chat_threads.id", ondelete="CASCADE"), index=True, nullable=False
    )
    role: Mapped[str] = mapped_column(String(16), default="user", nullable=False)
    content: Mapped[str] = mapped_column(Text, default="", nullable=False)


class SnippetRecord(OwnedMixin, Base):
    __tablename__ = "snippets"

    title: Mapped[str] = mapped_column(String(160), nullable=False)
    language: Mapped[str] = mapped_column(String(32), nullable=False)
    source: Mapped[str] = mapped_column(Text, nullable=False)
    output: Mapped[str] = mapped_column(Text, default="", nullable=False)
    failed: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    duration_ms: Mapped[int] = mapped_column(Integer, default=0, nullable=False)


OWNED_MODELS = {
    "notes": NoteRecord,
    "documents": DocumentRecord,
    "threads": ChatThreadRecord,
    "messages": ChatMessageRecord,
    "snippets": SnippetRecord,
    "contacts": ContactRecord,
    "organizations": OrganizationRecord,
    "pipeline": PipelineItemRecord,
    "tasks": TaskRecord,
    "transactions": TransactionRecord,
    "vault": VaultEntryRecord,
    "inbox": InboxMessageRecord,
    "activity": ActivityEntryRecord,
}
