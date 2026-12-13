from __future__ import annotations

import time

import httpx
from fastapi import APIRouter, HTTPException, status

from config import get_settings
from schemas import RunRequest, RunResult
from security import CurrentUser

router = APIRouter(prefix="/api/sandbox", tags=["sandbox"])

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

RUN_TIMEOUT_MS = 3000
COMPILE_TIMEOUT_MS = 3000
UNAVAILABLE = "Środowisko wykonawcze niedostępne. Spróbuj ponownie za chwilę."


def _execute(language: str, source: str) -> dict | None:
    base = get_settings().piston_url.rstrip("/")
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


@router.post("/run/", response_model=RunResult)
def run(request: RunRequest, user: CurrentUser) -> RunResult:
    if not get_settings().sandbox_enabled:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=UNAVAILABLE)
    if request.language not in ALLOWED_LANGUAGES:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Nieobsługiwany język."
        )

    started = time.perf_counter()
    payload = _execute(request.language, request.source)
    if payload is None:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=UNAVAILABLE)

    run_stage = payload.get("run") or {}
    compile_stage = payload.get("compile") or {}
    output = "\n".join(
        part
        for part in (compile_stage.get("stderr"), run_stage.get("stdout"), run_stage.get("stderr"))
        if part
    )
    return RunResult(
        output=output or "Program zakończył się bez wyjścia.",
        failed=bool(run_stage.get("code")) or bool(compile_stage.get("code")),
        duration_ms=int((time.perf_counter() - started) * 1000),
        exit_code=run_stage.get("code"),
    )


@router.get("/config/")
def config(user: CurrentUser) -> dict:
    return {
        "endpoint": get_settings().piston_url,
        "enabled": get_settings().sandbox_enabled,
        "languages": [
            {"id": key, "runtime": value, "version": RUNTIME_VERSIONS[key]}
            for key, value in ALLOWED_LANGUAGES.items()
        ],
    }
