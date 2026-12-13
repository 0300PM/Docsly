from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.exceptions import RequestValidationError
from pydantic import ValidationError
from sqlalchemy import text

from config import get_settings
from crud import (
    Collection,
    create_record,
    delete_record,
    fetch_record,
    list_records,
    update_record,
)
from domain import slugify
from models import (
    ActivityEntryRecord,
    ContactRecord,
    DocumentRecord,
    InboxMessageRecord,
    NoteRecord,
    OrganizationRecord,
    PipelineItemRecord,
    TaskRecord,
    TransactionRecord,
    VaultEntryRecord,
    WorkspaceRecord,
)
from schemas import (
    ActivityEntry,
    ActivityEntryPatch,
    Contact,
    ContactPatch,
    DocumentFile,
    DocumentPatch,
    InboxMessage,
    InboxMessagePatch,
    Note,
    NotePatch,
    Organization,
    OrganizationPatch,
    PipelineItem,
    PipelineItemPatch,
    StageRequest,
    TaskItem,
    TaskPatch,
    Transaction,
    TransactionPatch,
    VaultEntry,
    VaultEntryPatch,
    Workspace,
    WorkspacePatch,
)
from db import get_db
from security import CurrentUser, DbSession, current_user, resolve_workspace

router = APIRouter(prefix="/api", tags=["workspace"])
API_VERSION = "2.0.0"

NOTES = Collection(NoteRecord, Note, NotePatch)
DOCUMENTS = Collection(DocumentRecord, DocumentFile, DocumentPatch)
CONTACTS = Collection(ContactRecord, Contact, ContactPatch)
ORGANIZATIONS = Collection(OrganizationRecord, Organization, OrganizationPatch)
PIPELINE = Collection(PipelineItemRecord, PipelineItem, PipelineItemPatch)
TASKS = Collection(TaskRecord, TaskItem, TaskPatch)
TRANSACTIONS = Collection(TransactionRecord, Transaction, TransactionPatch)
VAULT = Collection(VaultEntryRecord, VaultEntry, VaultEntryPatch, secret_field="secret")
INBOX = Collection(InboxMessageRecord, InboxMessage, InboxMessagePatch)
ACTIVITY = Collection(ActivityEntryRecord, ActivityEntry, ActivityEntryPatch, limit=200)


def _workspace(session: DbSession, user: CurrentUser) -> WorkspaceRecord:
    return resolve_workspace(session, user)


def _id(raw: str) -> uuid.UUID:
    try:
        return uuid.UUID(raw)
    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Nieprawidłowy identyfikator."
        ) from error


@router.get("/workspace/", response_model=Workspace)
def read_workspace(user: CurrentUser, session: DbSession) -> Workspace:
    return Workspace.model_validate(_workspace(session, user))


@router.patch("/workspace/", response_model=Workspace)
def patch_workspace(payload: WorkspacePatch, user: CurrentUser, session: DbSession) -> Workspace:
    workspace = _workspace(session, user)
    workspace.name = payload.name
    workspace.slug = slugify(payload.name)
    session.commit()
    session.refresh(workspace)
    return Workspace.model_validate(workspace)


@router.get("/workspace/snapshot/")
def workspace_snapshot(user: CurrentUser, session: DbSession) -> dict:
    workspace = _workspace(session, user)
    return {
        "workspace": Workspace.model_validate(workspace),
        "notes": list_records(session, NOTES, workspace),
        "documents": list_records(session, DOCUMENTS, workspace),
        "tasks": list_records(session, TASKS, workspace),
    }


@router.delete("/workspace/snapshot/", status_code=status.HTTP_204_NO_CONTENT)
def delete_workspace(user: CurrentUser, session: DbSession) -> None:
    workspace = _workspace(session, user)
    session.delete(workspace)
    session.commit()


@router.get("/public/documents/{document_id}/", response_model=DocumentFile)
def public_document(document_id: str, session: DbSession) -> DocumentFile:
    document = session.get(DocumentRecord, _id(document_id))
    if document is None or not document.shared:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Dokument nie jest udostępniony.")
    return DocumentFile.model_validate(document)


def register(path: str, collection: Collection, tag: str) -> None:
    schema = collection.schema
    dependencies = [Depends(current_user), Depends(get_db)]
    item_path = f"{path}{{item_id}}/"

    def list_items(user: CurrentUser, session: DbSession):
        return list_records(session, collection, _workspace(session, user))

    def create_item(payload: dict, user: CurrentUser, session: DbSession):
        try:
            parsed = schema.model_validate(payload)
        except ValidationError as error:
            raise RequestValidationError(error.errors()) from error
        return create_record(session, collection, _workspace(session, user), parsed)

    def read_item(item_id: str, user: CurrentUser, session: DbSession):
        return collection.serialise(
            fetch_record(session, collection, _workspace(session, user), _id(item_id))
        )

    def patch_item(item_id: str, payload: dict, user: CurrentUser, session: DbSession):
        try:
            parsed = collection.patch_schema.model_validate(payload)
        except ValidationError as error:
            raise RequestValidationError(error.errors()) from error
        return update_record(session, collection, _workspace(session, user), _id(item_id), parsed)

    def delete_item(item_id: str, user: CurrentUser, session: DbSession) -> None:
        delete_record(session, collection, _workspace(session, user), _id(item_id))

    router.add_api_route(
        path,
        list_items,
        methods=["GET"],
        response_model=list[schema],
        tags=[tag],
        name=f"list-{tag}",
    )
    router.add_api_route(
        path,
        create_item,
        methods=["POST"],
        response_model=schema,
        status_code=status.HTTP_201_CREATED,
        tags=[tag],
        name=f"create-{tag}",
        dependencies=dependencies,
        openapi_extra={
            "requestBody": {
                "content": {"application/json": {"schema": collection.patch_schema.model_json_schema()}}
            }
        },
    )
    router.add_api_route(
        item_path,
        read_item,
        methods=["GET"],
        response_model=schema,
        tags=[tag],
        name=f"read-{tag}",
    )
    router.add_api_route(
        item_path,
        patch_item,
        methods=["PATCH"],
        response_model=schema,
        tags=[tag],
        name=f"patch-{tag}",
        dependencies=dependencies,
        openapi_extra={"requestBody": {"content": {"application/json": {"schema": schema.model_json_schema()}}}},
    )
    router.add_api_route(
        item_path,
        delete_item,
        methods=["DELETE"],
        status_code=status.HTTP_204_NO_CONTENT,
        tags=[tag],
        name=f"delete-{tag}",
    )


register("/notes/", NOTES, "notes")
register("/documents/", DOCUMENTS, "documents")
register("/crm/contacts/", CONTACTS, "crm")
register("/crm/organizations/", ORGANIZATIONS, "crm")
register("/crm/pipeline/", PIPELINE, "crm")
register("/tasks/", TASKS, "tasks")
register("/finance/transactions/", TRANSACTIONS, "finance")
register("/vault/", VAULT, "vault")
register("/inbox/", INBOX, "inbox")
register("/activity/", ACTIVITY, "activity")


@router.post("/documents/{document_id}/share/", response_model=DocumentFile)
def share_document(document_id: str, user: CurrentUser, session: DbSession) -> DocumentFile:
    workspace = _workspace(session, user)
    document = fetch_record(session, DOCUMENTS, workspace, _id(document_id))
    document.shared = not document.shared
    session.commit()
    session.refresh(document)
    return DocumentFile.model_validate(document)


@router.post("/crm/pipeline/{item_id}/stage/", response_model=PipelineItem)
def move_pipeline_item(
    item_id: str, payload: StageRequest, user: CurrentUser, session: DbSession
) -> PipelineItem:
    workspace = _workspace(session, user)
    item = fetch_record(session, PIPELINE, workspace, _id(item_id))
    item.stage = payload.stage
    if payload.probability is not None:
        item.probability = payload.probability
    session.commit()
    session.refresh(item)
    return PipelineItem.model_validate(item)


@router.get("/health/", tags=["system"])
def health(session: DbSession) -> dict:
    try:
        session.execute(text("SELECT 1"))
    except Exception:  # noqa: BLE001 - baza może być niedostępna
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={"status": "degraded", "database": "down"},
        )
    return {"status": "ok", "database": "up", "version": API_VERSION}
