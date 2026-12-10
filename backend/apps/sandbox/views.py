from __future__ import annotations

import time

import httpx
from django.conf import settings
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.throttling import UserRateThrottle
from rest_framework.views import APIView

from .serializers import ALLOWED_LANGUAGES, RUNTIME_VERSIONS, RunRequestSerializer


def _execute(language: str, source: str) -> dict | None:
    base = settings.PISTON_URL.rstrip("/")
    body = {
        "language": ALLOWED_LANGUAGES[language],
        "version": RUNTIME_VERSIONS[language],
        "files": [{"content": source}],
        "stdin": "",
        "run_timeout": RUN_TIMEOUT_MS,
        "compile_timeout": COMPILE_TIMEOUT_MS,
    }
    with httpx.Client(timeout=45.0) as client:
        try:
            response = client.post(f"{base}/api/v2/execute", json=body)
            if response.status_code == 400 and "runtime is unknown" in response.text:
                install = client.post(
                    f"{base}/api/v2/packages",
                    json={"language": ALLOWED_LANGUAGES[language], "version": RUNTIME_VERSIONS[language]},
                    timeout=180.0,
                )
                if install.status_code >= 400:
                    return None
                response = client.post(f"{base}/api/v2/execute", json=body)
            response.raise_for_status()
            return response.json()
        except httpx.HTTPError:
            return None


RUN_TIMEOUT_MS = 3000
COMPILE_TIMEOUT_MS = 3000


class RunThrottle(UserRateThrottle):
    rate = "30/min"


class RunView(APIView):
    permission_classes = (IsAuthenticated,)
    throttle_classes = (RunThrottle,)

    def post(self, request: Request) -> Response:
        serializer = RunRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        language = serializer.validated_data["language"]
        source = serializer.validated_data["source"]

        started = time.perf_counter()
        payload = _execute(language, source)
        if payload is None:
            return Response(
                {"detail": "Środowisko wykonawcze niedostępne. Spróbuj ponownie za chwilę."},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )

        run = payload.get("run") or {}
        compile_stage = payload.get("compile") or {}
        output = "\n".join(
            part for part in (compile_stage.get("stderr"), run.get("stdout"), run.get("stderr")) if part
        )
        failed = bool(run.get("code")) or bool(compile_stage.get("code"))

        return Response(
            {
                "output": output or "Program zakończył się bez wyjścia.",
                "failed": failed,
                "durationMs": int((time.perf_counter() - started) * 1000),
                "exitCode": run.get("code"),
            }
        )


class ConfigView(APIView):
    permission_classes = (IsAuthenticated,)

    def get(self, request: Request) -> Response:
        return Response(
            {
                "endpoint": settings.PISTON_URL,
                "languages": [
                    {"id": key, "runtime": value, "version": RUNTIME_VERSIONS[key]}
                    for key, value in ALLOWED_LANGUAGES.items()
                ],
            }
        )
