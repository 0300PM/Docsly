use std::path::{Path, PathBuf};

use axum::extract::State;
use axum::http::{header, StatusCode};
use axum::response::{IntoResponse, Response};

use crate::error::ApiResult;
use crate::models::Health;
use crate::state::AppState;

pub async fn health(State(state): State<AppState>) -> ApiResult<axum::Json<Health>> {
    let database = match sqlx::query_scalar::<_, i64>("SELECT 1")
        .fetch_one(&state.pool)
        .await
    {
        Ok(_) => "up",
        Err(_) => "down",
    };
    Ok(axum::Json(Health {
        status: "ok",
        database,
        version: crate::config::API_VERSION,
    }))
}

pub async fn web(State(state): State<AppState>) -> Response {
    let Some(directory) = state.config.static_dir.clone() else {
        return StatusCode::NOT_FOUND.into_response();
    };
    match tokio::fs::read(directory.join("index.html")).await {
        Ok(bytes) => ([(header::CONTENT_TYPE, "text/html; charset=utf-8")], bytes).into_response(),
        Err(_) => StatusCode::NOT_FOUND.into_response(),
    }
}

pub async fn route(State(state): State<AppState>, request: axum::extract::Request) -> Response {
    let Some(directory) = state.config.static_dir.clone() else {
        return StatusCode::NOT_FOUND.into_response();
    };

    let path = request.uri().path().trim_start_matches('/');
    if path.starts_with("api/") || path.starts_with("ws/") {
        return StatusCode::NOT_FOUND.into_response();
    }

    let candidate = resolve(&directory, path);
    match tokio::fs::read(&candidate).await {
        Ok(bytes) => ([(header::CONTENT_TYPE, mime_for(&candidate))], bytes).into_response(),
        Err(_) => StatusCode::NOT_FOUND.into_response(),
    }
}

fn resolve(directory: &Path, path: &str) -> PathBuf {
    if path.is_empty() {
        return directory.join("index.html");
    }
    let requested = directory.join(path);
    if requested.is_file() {
        return requested;
    }
    let nested = directory.join(path).join("index.html");
    if nested.is_file() {
        return nested;
    }
    directory.join("index.html")
}

pub fn mime_for(path: &std::path::Path) -> &'static str {
    match path.extension().and_then(|extension| extension.to_str()) {
        Some("html") => "text/html; charset=utf-8",
        Some("js") | Some("mjs") => "text/javascript; charset=utf-8",
        Some("css") => "text/css; charset=utf-8",
        Some("json") => "application/json",
        Some("svg") => "image/svg+xml",
        Some("png") => "image/png",
        Some("jpg") | Some("jpeg") => "image/jpeg",
        Some("webp") => "image/webp",
        Some("woff2") => "font/woff2",
        Some("ico") => "image/x-icon",
        Some("txt") => "text/plain; charset=utf-8",
        _ => "application/octet-stream",
    }
}
