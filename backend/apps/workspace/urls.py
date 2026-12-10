from django.urls import include, path
from rest_framework.routers import DefaultRouter

from . import views

router = DefaultRouter()
router.register("notes", views.NoteViewSet, basename="note")
router.register("documents", views.DocumentViewSet, basename="document")
router.register("crm/contacts", views.ContactViewSet, basename="contact")
router.register("crm/organizations", views.OrganizationViewSet, basename="organization")
router.register("crm/pipeline", views.PipelineItemViewSet, basename="pipeline")
router.register("tasks", views.TaskViewSet, basename="task")
router.register("finance/transactions", views.TransactionViewSet, basename="transaction")
router.register("vault", views.VaultEntryViewSet, basename="vault")
router.register("inbox", views.InboxMessageViewSet, basename="inbox")
router.register("activity", views.ActivityEntryViewSet, basename="activity")

urlpatterns = [
    path("workspace/", views.WorkspaceView.as_view(), name="workspace"),
    path("workspace/snapshot/", views.WorkspaceSnapshotView.as_view(), name="workspace-snapshot"),
    path("public/documents/<uuid:document_id>/", views.PublicDocumentView.as_view(), name="public-document"),
    path("", include(router.urls)),
]
