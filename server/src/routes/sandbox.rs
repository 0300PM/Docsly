use std::time::Instant;

use axum::extract::State;
use axum::Json;
use serde_json::{json, Value};

use crate::collections;
use crate::error::{ApiError, ApiResult};
use crate::models::{RunRequest, RunResult};
use crate::state::{user_from_request, workspace_for, AppState};

const MAX_SOURCE: usize = 128 * 1024;
const LANGUAGES: [&str; 6] = ["python", "javascript", "typescript", "go", "rust", "bash"];

pub async fn config(
    State(state): State<AppState>,
    headers: axum::http::HeaderMap,
) -> ApiResult<Json<Value>> {
    let user = user_from_request(&state, &headers).await?;
    workspace_for(&state, &user).await?;
    Ok(Json(json!({
        "enabled": state.config.sandbox_enabled,
        "pistonUrl": crate::assistant::piston_url(&state.config),
        "languages": LANGUAGES,
    })))
}

pub async fn run(
    State(state): State<AppState>,
    headers: axum::http::HeaderMap,
    Json(body): Json<RunRequest>,
) -> ApiResult<Json<RunResult>> {
    let user = user_from_request(&state, &headers).await?;
    let workspace = workspace_for(&state, &user).await?;

    if !state.config.sandbox_enabled {
        return Err(ApiError::forbidden("Piaskownica jest wyłączona."));
    }
    if !LANGUAGES.contains(&body.language.as_str()) {
        return Err(ApiError::invalid("Nieobsługiwany język."));
    }
    if body.source.len() > MAX_SOURCE {
        return Err(ApiError::invalid("Kod przekracza limit 128 KB."));
    }

    let started = Instant::now();
    let endpoint = format!(
        "{}/api/v2/execute",
        crate::assistant::piston_url(&state.config).trim_end_matches('/')
    );
    let payload = json!({
        "language": body.language,
        "version": "*",
        "files": [{ "content": body.source }],
        "run_timeout": 5000,
    });

    let response = state
        .client
        .post(&endpoint)
        .json(&payload)
        .send()
        .await
        .map_err(|_| ApiError::unavailable("Piaskownica jest niedostępna."))?;

    if !response.status().is_success() {
        return Err(ApiError::unavailable(format!(
            "Piaskownica zwróciła błąd {}.",
            response.status()
        )));
    }

    let result: Value = response
        .json()
        .await
        .map_err(|_| ApiError::unavailable("Nieprawidłowa odpowiedź piaskownicy."))?;
    let stdout = result
        .get("run")
        .and_then(|run| run.get("stdout"))
        .and_then(Value::as_str)
        .unwrap_or_default();
    let stderr = result
        .get("run")
        .and_then(|run| run.get("stderr"))
        .and_then(Value::as_str)
        .unwrap_or_default();
    let code = result
        .get("run")
        .and_then(|run| run.get("code"))
        .and_then(Value::as_i64);

    let output = if stderr.is_empty() {
        stdout.to_string()
    } else {
        format!("{stdout}{stderr}")
    };

    let snippet = RunResult {
        output: output.clone(),
        failed: code.unwrap_or(0) != 0,
        duration_ms: started.elapsed().as_millis() as i64,
        exit_code: code,
    };

    let spec = collections::spec("snippets").unwrap();
    let mut input = serde_json::Map::new();
    input.insert("title".into(), Value::String(body.language.clone()));
    input.insert("language".into(), Value::String(body.language));
    input.insert("source".into(), Value::String(body.source));
    input.insert("output".into(), Value::String(output));
    input.insert("failed".into(), Value::Bool(snippet.failed));
    input.insert("durationMs".into(), Value::from(snippet.duration_ms));
    collections::create(&state, &spec, &workspace.id, &input).await?;

    Ok(Json(snippet))
}
