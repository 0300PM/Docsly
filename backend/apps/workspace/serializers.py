from __future__ import annotations

import base64
import hashlib

from cryptography.fernet import Fernet
from django.conf import settings
from rest_framework import serializers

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


def _fernet() -> Fernet:
    digest = hashlib.sha256(settings.VAULT_SECRET.encode("utf-8")).digest()
    return Fernet(base64.urlsafe_b64encode(digest))


class WorkspaceSerializer(serializers.ModelSerializer):
    class Meta:
        model = Workspace
        fields = ("id", "name", "slug", "plan", "created_at")


class NoteSerializer(serializers.ModelSerializer):
    class Meta:
        model = Note
        fields = ("id", "title", "body", "tags", "pinned", "folder", "created_at", "updated_at")


class DocumentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Document
        fields = ("id", "name", "kind", "folder", "content", "size", "shared", "created_at", "updated_at")


class ContactSerializer(serializers.ModelSerializer):
    class Meta:
        model = Contact
        fields = (
            "id",
            "name",
            "email",
            "phone",
            "organization",
            "role",
            "status",
            "value",
            "source",
            "last_contact",
            "notes",
            "created_at",
            "updated_at",
        )


class OrganizationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Organization
        fields = ("id", "name", "category", "size", "website", "created_at", "updated_at")


class PipelineItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = PipelineItem
        fields = (
            "id",
            "title",
            "value",
            "stage",
            "probability",
            "contact",
            "expected_close_date",
            "notes",
            "created_at",
            "updated_at",
        )


class TaskSerializer(serializers.ModelSerializer):
    class Meta:
        model = Task
        fields = ("id", "title", "description", "priority", "status", "tags", "due_date", "created_at", "updated_at")


class TransactionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Transaction
        fields = ("id", "date", "type", "account", "category", "amount", "note", "created_at", "updated_at")


class VaultEntrySerializer(serializers.ModelSerializer):
    class Meta:
        model = VaultEntry
        fields = ("id", "service", "login", "secret", "notes", "created_at", "updated_at")
        extra_kwargs = {"secret": {"write_only": False}}

    def to_representation(self, instance: VaultEntry) -> dict:
        data = super().to_representation(instance)
        data["secret"] = _fernet().decrypt(instance.secret.encode("utf-8")).decode("utf-8")
        return data

    def to_internal_value(self, data: dict) -> dict:
        values = super().to_internal_value(data)
        if "secret" in values:
            values["secret"] = _fernet().encrypt(values["secret"].encode("utf-8")).decode("utf-8")
        return values


class InboxMessageSerializer(serializers.ModelSerializer):
    class Meta:
        model = InboxMessage
        fields = (
            "id",
            "subject",
            "sender",
            "preview",
            "body",
            "read",
            "starred",
            "received_at",
            "created_at",
            "updated_at",
        )


class ActivityEntrySerializer(serializers.ModelSerializer):
    class Meta:
        model = ActivityEntry
        fields = ("id", "type", "title", "detail", "actor", "created_at", "updated_at")
