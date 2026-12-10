from __future__ import annotations

import uuid

from django.db import models


class OwnedQuerySet(models.QuerySet):
    def for_owner(self, owner):
        return self.filter(workspace__owner=owner)


class Workspace(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    owner = models.ForeignKey(
        "auth.User", on_delete=models.CASCADE, related_name="workspaces", null=True, blank=True
    )
    name = models.CharField(max_length=120, default="Moja przestrzeń")
    slug = models.SlugField(max_length=120, default="moja-przestrzen")
    plan = models.CharField(max_length=16, default="free")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("created_at",)

    def __str__(self) -> str:
        return self.name


class OwnedModel(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    workspace = models.ForeignKey(Workspace, on_delete=models.CASCADE, related_name="%(class)ss")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = OwnedQuerySet.as_manager()

    class Meta:
        abstract = True
        ordering = ("-created_at",)


class Note(OwnedModel):
    title = models.CharField(max_length=200, default="Bez tytułu")
    body = models.TextField(blank=True, default="")
    tags = models.JSONField(default=list, blank=True)
    pinned = models.BooleanField(default=False)
    folder = models.CharField(max_length=80, default="Notatki")


class Document(OwnedModel):
    name = models.CharField(max_length=200)
    kind = models.CharField(max_length=16, default="doc")
    folder = models.CharField(max_length=80, default="Dokumenty")
    content = models.TextField(blank=True, default="")
    size = models.PositiveIntegerField(default=0)
    shared = models.BooleanField(default=False)


class Contact(OwnedModel):
    name = models.CharField(max_length=160)
    email = models.EmailField(blank=True, default="")
    phone = models.CharField(max_length=40, blank=True, default="")
    organization = models.CharField(max_length=160, blank=True, default="")
    role = models.CharField(max_length=120, blank=True, default="")
    status = models.CharField(max_length=8, default="warm")
    value = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    source = models.CharField(max_length=80, blank=True, default="")
    last_contact = models.DateTimeField(null=True, blank=True)
    notes = models.TextField(blank=True, default="")


class Organization(OwnedModel):
    name = models.CharField(max_length=160)
    category = models.CharField(max_length=80, blank=True, default="")
    size = models.CharField(max_length=40, blank=True, default="")
    website = models.URLField(blank=True, default="")


class PipelineItem(OwnedModel):
    title = models.CharField(max_length=200)
    value = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    stage = models.CharField(max_length=16, default="discovery")
    probability = models.PositiveSmallIntegerField(default=15)
    contact = models.ForeignKey(Contact, null=True, blank=True, on_delete=models.SET_NULL, related_name="deals")
    expected_close_date = models.DateTimeField(null=True, blank=True)
    notes = models.TextField(blank=True, default="")


class Task(OwnedModel):
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True, default="")
    priority = models.CharField(max_length=8, default="medium")
    status = models.CharField(max_length=16, default="pending")
    tags = models.JSONField(default=list, blank=True)
    due_date = models.DateTimeField(null=True, blank=True)


class Transaction(OwnedModel):
    date = models.DateField()
    type = models.CharField(max_length=8, default="expense")
    account = models.CharField(max_length=80, default="Firmowe")
    category = models.CharField(max_length=80, default="Inne")
    amount = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    note = models.TextField(blank=True, default="")


class VaultEntry(OwnedModel):
    service = models.CharField(max_length=160)
    login = models.CharField(max_length=200, blank=True, default="")
    secret = models.TextField(default="")
    notes = models.TextField(blank=True, default="")


class InboxMessage(OwnedModel):
    subject = models.CharField(max_length=240)
    sender = models.CharField(max_length=160)
    preview = models.TextField(blank=True, default="")
    body = models.TextField(blank=True, default="")
    read = models.BooleanField(default=False)
    starred = models.BooleanField(default=False)
    received_at = models.DateTimeField(null=True, blank=True)


class ActivityEntry(OwnedModel):
    type = models.CharField(max_length=16, default="note")
    title = models.CharField(max_length=240)
    detail = models.TextField(blank=True, default="")
    actor = models.CharField(max_length=120, default="Ty")
