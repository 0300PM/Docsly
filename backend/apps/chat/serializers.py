from __future__ import annotations

from rest_framework import serializers

from .models import ChatMessage, ChatThread, Snippet


class ChatThreadSerializer(serializers.ModelSerializer):
    class Meta:
        model = ChatThread
        fields = ("id", "title", "model", "created_at", "updated_at")


class ChatMessageSerializer(serializers.ModelSerializer):
    thread = serializers.PrimaryKeyRelatedField(queryset=ChatThread.objects.all())

    class Meta:
        model = ChatMessage
        fields = ("id", "thread", "role", "content", "created_at", "updated_at")


class SnippetSerializer(serializers.ModelSerializer):
    class Meta:
        model = Snippet
        fields = ("id", "title", "language", "source", "output", "failed", "duration_ms", "created_at", "updated_at")
