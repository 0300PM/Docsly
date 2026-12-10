from __future__ import annotations

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "Tworzy konto startowe i przykładową przestrzeń."

    def add_arguments(self, parser) -> None:
        parser.add_argument("--email", default="dev@docsly.local")
        parser.add_argument("--password", default="docsly-dev")

    def handle(self, *args, **options) -> None:
        User = get_user_model()
        email = options["email"]
        password = options["password"]
        user, created = User.objects.get_or_create(
            username=email, defaults={"email": email, "is_staff": True, "is_superuser": True}
        )
        if created:
            user.set_password(password)
            user.save(update_fields=("password",))
            self.stdout.write(self.style.SUCCESS(f"Utworzono konto {email}."))
        else:
            self.stdout.write(f"Konto {email} już istnieje.")
