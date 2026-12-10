from __future__ import annotations

from django.db import transaction
from django.shortcuts import get_object_or_404
from rest_framework import mixins, status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import (
    ActivityEntry,
    Contact,
    Document,
    InboxMessage,
    Note,
    Organization,
    PipelineItem,
    Task,
    Transaction,
    VaultEntry,
    Workspace,
)
from .serializers import (
    ActivityEntrySerializer,
    ContactSerializer,
    DocumentSerializer,
    InboxMessageSerializer,
    NoteSerializer,
    OrganizationSerializer,
    PipelineItemSerializer,
    TaskSerializer,
    TransactionSerializer,
    VaultEntrySerializer,
    WorkspaceSerializer,
)


def resolve_workspace(request: Request) -> Workspace:
    workspace = Workspace.objects.filter(owner=request.user).first()
    if workspace is None:
        workspace = Workspace.objects.create(owner=request.user, name="Moja przestrzeń")
    return workspace


class WorkspaceView(APIView):
    permission_classes = (IsAuthenticated,)

    def get(self, request: Request) -> Response:
        return Response(WorkspaceSerializer(resolve_workspace(request)).data)

    def patch(self, request: Request) -> Response:
        workspace = resolve_workspace(request)
        serializer = WorkspaceSerializer(workspace, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)


class PaginatedResponseMixin:
    def list(self, request: Request, *args, **kwargs) -> Response:
        queryset = self.filter_queryset(self.get_queryset())
        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        return Response(self.get_serializer(queryset, many=True).data)


class WorkspaceScopedViewSet(
    PaginatedResponseMixin,
    mixins.ListModelMixin,
    mixins.CreateModelMixin,
    mixins.RetrieveModelMixin,
    mixins.UpdateModelMixin,
    mixins.DestroyModelMixin,
    viewsets.GenericViewSet,
):
    permission_classes = (IsAuthenticated,)

    def get_queryset(self):
        return self.queryset.filter(workspace__owner=self.request.user)

    def perform_create(self, serializer) -> None:
        serializer.save(workspace=resolve_workspace(self.request))


class NoteViewSet(WorkspaceScopedViewSet):
    queryset = Note.objects.all()
    serializer_class = NoteSerializer


class DocumentViewSet(WorkspaceScopedViewSet):
    queryset = Document.objects.all()
    serializer_class = DocumentSerializer

    @action(detail=True, methods=("post",), url_path="share")
    def share(self, request: Request, pk: str | None = None) -> Response:
        document = self.get_object()
        document.shared = not document.shared
        document.save(update_fields=("shared", "updated_at"))
        return Response({"id": str(document.id), "shared": document.shared})


class ContactViewSet(WorkspaceScopedViewSet):
    queryset = Contact.objects.all()
    serializer_class = ContactSerializer


class OrganizationViewSet(WorkspaceScopedViewSet):
    queryset = Organization.objects.all()
    serializer_class = OrganizationSerializer


class PipelineItemViewSet(WorkspaceScopedViewSet):
    queryset = PipelineItem.objects.select_related("contact")
    serializer_class = PipelineItemSerializer

    @action(detail=True, methods=("post",), url_path="stage")
    def stage(self, request: Request, pk: str | None = None) -> Response:
        item = self.get_object()
        stage = request.data.get("stage")
        probability = request.data.get("probability", item.probability)
        if not stage:
            return Response({"detail": "Brak etapu."}, status=status.HTTP_400_BAD_REQUEST)
        item.stage = stage
        item.probability = probability
        item.save(update_fields=("stage", "probability", "updated_at"))
        return Response(PipelineItemSerializer(item).data)


class TaskViewSet(WorkspaceScopedViewSet):
    queryset = Task.objects.all()
    serializer_class = TaskSerializer


class TransactionViewSet(WorkspaceScopedViewSet):
    queryset = Transaction.objects.all()
    serializer_class = TransactionSerializer


class VaultEntryViewSet(WorkspaceScopedViewSet):
    queryset = VaultEntry.objects.all()
    serializer_class = VaultEntrySerializer


class InboxMessageViewSet(WorkspaceScopedViewSet):
    queryset = InboxMessage.objects.all()
    serializer_class = InboxMessageSerializer


class ActivityEntryViewSet(
    mixins.ListModelMixin,
    mixins.CreateModelMixin,
    mixins.DestroyModelMixin,
    viewsets.GenericViewSet,
):
    queryset = ActivityEntry.objects.all()
    serializer_class = ActivityEntrySerializer
    permission_classes = (IsAuthenticated,)

    def get_queryset(self):
        return self.queryset.filter(workspace__owner=self.request.user)[:200]

    def perform_create(self, serializer) -> None:
        serializer.save(workspace=resolve_workspace(self.request))


class PublicDocumentView(APIView):
    permission_classes = ()
    authentication_classes = ()

    def get(self, request: Request, document_id: str) -> Response:
        document = get_object_or_404(Document, id=document_id, shared=True)
        return Response(DocumentSerializer(document).data)


class WorkspaceSnapshotView(APIView):
    permission_classes = (IsAuthenticated,)

    def get(self, request: Request) -> Response:
        workspace = resolve_workspace(request)
        return Response(
            {
                "workspace": WorkspaceSerializer(workspace).data,
                "notes": NoteSerializer(workspace.notes.all(), many=True).data,
                "documents": DocumentSerializer(workspace.documents.all(), many=True).data,
                "tasks": TaskSerializer(workspace.tasks.all(), many=True).data,
            }
        )

    @transaction.atomic
    def delete(self, request: Request) -> Response:
        workspace = resolve_workspace(request)
        workspace.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)
