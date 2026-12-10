from __future__ import annotations

import json
import logging

import httpx
from django.conf import settings
from django.http import StreamingHttpResponse
from rest_framework import mixins, status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response

from apps.workspace.views import resolve_workspace

from .models import ChatMessage, ChatThread, Snippet
from .serializers import ChatMessageSerializer, ChatThreadSerializer, SnippetSerializer

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = (
    "Jesteś asystentem w przestrzeni roboczej Docsly. Odpowiadaj zwięźle, po polsku, "
    "z naciskiem na praktyczne kroki dla programistów i pracy biurowej."
)


class ThreadViewSet(
    mixins.ListModelMixin,
    mixins.CreateModelMixin,
    mixins.RetrieveModelMixin,
    mixins.DestroyModelMixin,
    viewsets.GenericViewSet,
):
    serializer_class = ChatThreadSerializer
    permission_classes = (IsAuthenticated,)

    def get_queryset(self):
        return ChatThread.objects.filter(workspace__owner=self.request.user)

    def perform_create(self, serializer) -> None:
        serializer.save(workspace=resolve_workspace(self.request))

    @action(detail=True, methods=("post",), url_path="stream")
    def stream(self, request: Request, pk: str | None = None) -> StreamingHttpResponse:
        thread = self.get_object()
        prompt = (request.data.get("prompt") or "").strip()
        if not prompt:
            return Response({"detail": "Brak treści."}, status=status.HTTP_400_BAD_REQUEST)

        ChatMessage.objects.create(thread=thread, role="user", content=prompt)
        history = list(thread.messages.values("role", "content").order_by("-created_at")[:20])[::-1]
        assistant = ChatMessage.objects.create(thread=thread, role="assistant", content="")

        def generate():
            collected: list[str] = []
            try:
                for chunk in _provider_stream(history):
                    collected.append(chunk)
                    yield chunk.encode("utf-8")
            except Exception as exc:  # pragma: no cover - provider failure path
                logger.warning("assistant stream failed: %s", exc)
                fallback = "Asystent jest chwilowo niedostępny. Spróbuj ponownie za moment."
                collected.append(fallback)
                yield fallback.encode("utf-8")
            finally:
                assistant.content = "".join(collected)
                assistant.save(update_fields=("content", "updated_at"))
                ChatThread.objects.filter(pk=thread.pk).update(updated_at=assistant.updated_at)

        response = StreamingHttpResponse(generate(), content_type="text/plain; charset=utf-8")
        response["Cache-Control"] = "no-store"
        response["X-Accel-Buffering"] = "no"
        return response


def _provider_stream(history: list[dict]) -> list[str]:
    if not settings.ASSISTANT_PROVIDER_URL:
        last = history[-1]["content"] if history else ""
        return [f"Tryb demonstracyjny. Otrzymano: „{last[:200]}”."]
    payload = {
        "model": settings.ASSISTANT_MODEL,
        "stream": True,
        "messages": [{"role": "system", "content": SYSTEM_PROMPT}, *history],
    }
    with httpx.stream(
        "POST",
        settings.ASSISTANT_PROVIDER_URL,
        json=payload,
        headers={"authorization": f"Bearer {settings.ASSISTANT_API_KEY}"},
        timeout=60.0,
    ) as response:
        response.raise_for_status()
        for line in response.iter_lines():
            if not line or not line.startswith("data:"):
                continue
            data = line.removeprefix("data:").strip()
            if data == "[DONE]":
                break
            try:
                delta = json.loads(data)["choices"][0]["delta"].get("content", "")
            except (KeyError, IndexError, json.JSONDecodeError):
                continue
            if delta:
                yield delta


class MessageViewSet(
    mixins.ListModelMixin, mixins.CreateModelMixin, mixins.DestroyModelMixin, viewsets.GenericViewSet
):
    serializer_class = ChatMessageSerializer
    permission_classes = (IsAuthenticated,)

    def get_queryset(self):
        return ChatMessage.objects.filter(thread__workspace__owner=self.request.user)

    def perform_create(self, serializer) -> None:
        thread = serializer.validated_data["thread"]
        if thread.workspace.owner_id != self.request.user.id:
            raise PermissionDenied("Brak dostępu do rozmowy.")
        serializer.save()


class SnippetViewSet(
    mixins.ListModelMixin, mixins.CreateModelMixin, mixins.DestroyModelMixin, viewsets.GenericViewSet
):
    serializer_class = SnippetSerializer
    permission_classes = (IsAuthenticated,)

    def get_queryset(self):
        return Snippet.objects.filter(workspace__owner=self.request.user)[:50]

    def perform_create(self, serializer) -> None:
        serializer.save(workspace=resolve_workspace(self.request))
