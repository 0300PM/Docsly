from __future__ import annotations

from django.core.exceptions import ValidationError
from rest_framework import serializers

ALLOWED_LANGUAGES = {
    "python": "python",
    "typescript": "typescript",
    "javascript": "javascript",
    "go": "go",
    "rust": "rust",
    "cpp": "c++",
    "csharp": "csharp",
    "java": "java",
    "bash": "bash",
}

MAX_SOURCE_BYTES = 128 * 1024


class RunRequestSerializer(serializers.Serializer):
    language = serializers.CharField(max_length=32)
    source = serializers.CharField(allow_blank=False, trim_whitespace=False)

    def validate_language(self, value: str) -> str:
        if value not in ALLOWED_LANGUAGES:
            raise ValidationError("Nieobsługiwany język.")
        return value

    def validate_source(self, value: str) -> str:
        if len(value.encode("utf-8")) > MAX_SOURCE_BYTES:
            raise ValidationError("Kod przekracza limit 128 KB.")
        return value

    @property
    def runtime(self) -> str:
        return ALLOWED_LANGUAGES[self.validated_data["language"]]

