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

from .serializers import ALLOWED_LANGUAGES, RunRequestSerializer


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
        try:
            with httpx.Client(timeout=25.0) as client:
                response = client.post(
                    f"{settings.PISTON_URL.rstrip('/')}/api/v2/execute",
                    json={
                        "language": ALLOWED_LANGUAGES[language],
                        "version": "*",
                        "files": [{"content": source}],
                        "stdin": "",
                        "run_timeout": 8000,
                        "compile_timeout": 10000,
                    },
                )
                response.raise_for_status()
                payload = response.json()
        except httpx.HTTPError as exc:
            return Response(
                {"detail": f"Środowisko wykonawcze niedostępne: {exc}"},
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
        return Response({"endpoint": settings.PISTON_URL, "languages": list(ALLOWED_LANGUAGES)})
