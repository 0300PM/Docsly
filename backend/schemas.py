from __future__ import annotations

import uuid
from datetime import UTC, date, datetime
from decimal import Decimal
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, PlainSerializer, field_validator
from pydantic.alias_generators import to_camel

Priority = Annotated[str, Field(pattern="^(low|medium|high|critical)$")]
TaskStatus = Annotated[str, Field(pattern="^(pending|in-progress|completed|cancelled)$")]
RecordStatus = Annotated[str, Field(pattern="^(hot|warm|cold)$")]
ActivityType = Annotated[str, Field(pattern="^(call|email|meeting|task|note|deploy)$")]
TransactionType = Annotated[str, Field(pattern="^(income|expense)$")]
ChatRole = Annotated[str, Field(pattern="^(user|assistant|system)$")]
PipelineStage = Annotated[str, Field(pattern="^(discovery|proposal|negotiation|won|lost)$")]
DocumentKind = Annotated[str, Field(pattern="^(doc|sheet|board|spec)$")]

def _iso(value: datetime) -> str:
    moment = value if value.tzinfo else value.replace(tzinfo=UTC)
    return moment.astimezone(UTC).isoformat().replace("+00:00", "Z")


IsoDateTime = Annotated[
    datetime,
    PlainSerializer(_iso, return_type=str, when_used="json"),
]
IsoDate = Annotated[
    date,
    PlainSerializer(lambda value: value.isoformat(), return_type=str, when_used="json"),
]
Money = Annotated[Decimal, PlainSerializer(lambda value: float(value), return_type=float)]


class CamelModel(BaseModel):
    model_config = ConfigDict(
        alias_generator=to_camel,
        populate_by_name=True,
        from_attributes=True,
        serialize_by_alias=True,
    )


class Entity(CamelModel):
    id: uuid.UUID
    created_at: IsoDateTime
    updated_at: IsoDateTime


class User(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    email: str
    name: str
    role: str


class Workspace(CamelModel):
    id: uuid.UUID
    name: str = Field(default="Moja przestrzeń", min_length=1, max_length=120)
    slug: str = Field(default="moja-przestrzen", max_length=120)
    plan: str = Field(default="free", max_length=16)
    created_at: IsoDateTime


class WorkspacePatch(CamelModel):
    name: str = Field(min_length=1, max_length=120)


class Note(Entity):
    title: str = Field(default="Bez tytułu", min_length=1, max_length=200)
    body: str = ""
    tags: list[str] = Field(default_factory=list)
    pinned: bool = False
    folder: str = Field(default="Notatki", max_length=80)


class DocumentFile(Entity):
    name: str = Field(min_length=1, max_length=200)
    kind: DocumentKind = "doc"
    folder: str = Field(default="Dokumenty", max_length=80)
    content: str = ""
    size: int = Field(default=0, ge=0)
    shared: bool = False


class Contact(Entity):
    name: str = Field(min_length=1, max_length=160)
    email: str = Field(default="", max_length=254)
    phone: str = Field(default="", max_length=40)
    organization: str = Field(default="", max_length=160)
    role: str = Field(default="", max_length=120)
    status: RecordStatus = "warm"
    value: Money = Decimal("0")
    source: str = Field(default="", max_length=80)
    last_contact: IsoDateTime | None = None
    notes: str = ""


class Organization(Entity):
    name: str = Field(min_length=1, max_length=160)
    category: str = Field(default="", max_length=80)
    size: str = Field(default="", max_length=40)
    website: str = Field(default="", max_length=200)


class PipelineItem(Entity):
    title: str = Field(min_length=1, max_length=200)
    value: Money = Decimal("0")
    stage: PipelineStage = "discovery"
    probability: int = Field(default=15, ge=0, le=100)
    contact_id: uuid.UUID | None = None
    expected_close_date: IsoDateTime | None = None
    notes: str = ""


class TaskItem(Entity):
    title: str = Field(min_length=1, max_length=200)
    description: str = ""
    priority: Priority = "medium"
    status: TaskStatus = "pending"
    tags: list[str] = Field(default_factory=list)
    due_date: IsoDateTime | None = None


class Transaction(Entity):
    date: IsoDate
    type: TransactionType = "expense"
    account: str = Field(default="Firmowe", max_length=80)
    category: str = Field(default="Inne", max_length=80)
    amount: Money = Decimal("0")
    note: str = ""


class VaultEntry(Entity):
    service: str = Field(min_length=1, max_length=160)
    login: str = Field(default="", max_length=200)
    secret: str = ""
    notes: str = ""


class InboxMessage(Entity):
    subject: str = Field(min_length=1, max_length=240)
    sender: str = Field(min_length=1, max_length=160)
    preview: str = ""
    body: str = ""
    read: bool = False
    starred: bool = False
    received_at: IsoDateTime | None = None


class ActivityEntry(Entity):
    type: ActivityType = "note"
    title: str = Field(min_length=1, max_length=240)
    detail: str = ""
    actor: str = Field(default="Ty", max_length=120)


class ChatThread(Entity):
    title: str = Field(default="Nowa rozmowa", max_length=200)
    model: str = Field(default="docsly-assistant", max_length=80)


class ChatMessage(Entity):
    thread_id: uuid.UUID
    role: ChatRole = "user"
    content: str = ""


class Snippet(Entity):
    title: str = Field(max_length=160)
    language: str = Field(max_length=32)
    source: str
    output: str = ""
    failed: bool = False
    duration_ms: int = Field(default=0, ge=0)


class ChatPrompt(CamelModel):
    prompt: str = Field(min_length=1, max_length=8000)


class AssistantConfig(CamelModel):
    provider: str
    model: str
    configured: bool


class RunRequest(CamelModel):
    language: str = Field(max_length=32)
    source: str = Field(min_length=1)

    @field_validator("source")
    @classmethod
    def _limit_size(cls, value: str) -> str:
        if len(value.encode("utf-8")) > 128 * 1024:
            raise ValueError("Kod przekracza limit 128 KB.")
        return value


class RunResult(CamelModel):
    output: str
    failed: bool
    duration_ms: int
    exit_code: int | None = None


class TokenRequest(BaseModel):
    email: str
    password: str


class TokenResponse(BaseModel):
    access: str
    token_type: str = "bearer"
    expires_in: int
    user: User


class HealthResponse(BaseModel):
    status: str
    database: str
    version: str


class StageRequest(CamelModel):
    stage: PipelineStage
    probability: int | None = Field(default=None, ge=0, le=100)


class NotePatch(CamelModel):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    body: str | None = None
    tags: list[str] | None = None
    pinned: bool | None = None
    folder: str | None = Field(default=None, max_length=80)


class DocumentPatch(CamelModel):
    name: str | None = Field(default=None, min_length=1, max_length=200)
    kind: DocumentKind | None = None
    folder: str | None = Field(default=None, max_length=80)
    content: str | None = None
    size: int | None = Field(default=None, ge=0)
    shared: bool | None = None


class ContactPatch(CamelModel):
    name: str | None = Field(default=None, min_length=1, max_length=160)
    email: str | None = Field(default=None, max_length=254)
    phone: str | None = Field(default=None, max_length=40)
    organization: str | None = Field(default=None, max_length=160)
    role: str | None = Field(default=None, max_length=120)
    status: RecordStatus | None = None
    value: Money | None = None
    source: str | None = Field(default=None, max_length=80)
    last_contact: IsoDateTime | None = None
    notes: str | None = None


class OrganizationPatch(CamelModel):
    name: str | None = Field(default=None, min_length=1, max_length=160)
    category: str | None = Field(default=None, max_length=80)
    size: str | None = Field(default=None, max_length=40)
    website: str | None = Field(default=None, max_length=200)


class PipelineItemPatch(CamelModel):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    value: Money | None = None
    stage: PipelineStage | None = None
    probability: int | None = Field(default=None, ge=0, le=100)
    contact_id: uuid.UUID | None = None
    expected_close_date: IsoDateTime | None = None
    notes: str | None = None


class TaskPatch(CamelModel):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = None
    priority: Priority | None = None
    status: TaskStatus | None = None
    tags: list[str] | None = None
    due_date: IsoDateTime | None = None


class TransactionPatch(CamelModel):
    date: IsoDate | None = None
    type: TransactionType | None = None
    account: str | None = Field(default=None, max_length=80)
    category: str | None = Field(default=None, max_length=80)
    amount: Money | None = None
    note: str | None = None


class VaultEntryPatch(CamelModel):
    service: str | None = Field(default=None, min_length=1, max_length=160)
    login: str | None = Field(default=None, max_length=200)
    secret: str | None = None
    notes: str | None = None


class InboxMessagePatch(CamelModel):
    subject: str | None = Field(default=None, min_length=1, max_length=240)
    sender: str | None = Field(default=None, min_length=1, max_length=160)
    preview: str | None = None
    body: str | None = None
    read: bool | None = None
    starred: bool | None = None
    received_at: IsoDateTime | None = None


class ActivityEntryPatch(CamelModel):
    type: ActivityType | None = None
    title: str | None = Field(default=None, min_length=1, max_length=240)
    detail: str | None = None
    actor: str | None = Field(default=None, max_length=120)


class ChatThreadPatch(CamelModel):
    title: str | None = Field(default=None, max_length=200)
    model: str | None = Field(default=None, max_length=80)


class ChatMessagePatch(CamelModel):
    content: str | None = None


__all__ = [
    "ActivityEntry",
    "ChatMessage",
    "ChatPrompt",
    "ChatThread",
    "Contact",
    "DocumentFile",
    "HealthResponse",
    "InboxMessage",
    "Note",
    "Organization",
    "PipelineItem",
    "RunRequest",
    "RunResult",
    "Snippet",
    "StageRequest",
    "TaskItem",
    "TokenRequest",
    "TokenResponse",
    "Transaction",
    "User",
    "VaultEntry",
    "Workspace",
    "WorkspacePatch",
]
