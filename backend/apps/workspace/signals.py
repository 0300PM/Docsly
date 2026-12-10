from __future__ import annotations

from django.conf import settings
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.contrib.auth import get_user_model

from .models import Workspace

User = get_user_model()


@receiver(post_save, sender=User)
def create_default_workspace(sender, instance, created: bool, **kwargs) -> None:
    if created:
        Workspace.objects.get_or_create(owner=instance, defaults={"name": "Moja przestrzeń"})
