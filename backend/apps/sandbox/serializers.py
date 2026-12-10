from __future__ import annotations

from django.core.exceptions import ValidationError
from rest_framework import serializers

ALLOWED_LANGUAGES = {
    "python": "python",
    "typescript": "typescript",
    "javascript": "javascript",
    "go": "go",
    "rust": "rust",
    "java": "java",
    "bash": "bash",
}

RUNTIME_VERSIONS = {
    "python": "3.10.0",
    "typescript": "5.0.3",
    "javascript": "20.11.1",
    "go": "1.16.2",
    "rust": "1.68.2",
    "java": "15.0.2",
    "bash": "5.2.0",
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

