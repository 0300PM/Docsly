use axum::extract::{Path, State};
use axum::http::{HeaderMap, StatusCode};
use axum::Json;
use serde_json::{Map, Value};

use crate::collections;
use crate::error::{ApiError, ApiResult};
use crate::state::{user_from_request, workspace_for, AppState};

fn spec_or_error(name: &str) -> ApiResult<collections::Spec> {
    collections::spec(name).ok_or_else(|| ApiError::not_found("Nieznana kolekcja."))
}

pub async fn list(
    State(state): State<AppState>,
    headers: HeaderMap,
    Path(collection): Path<String>,
) -> ApiResult<Json<Vec<collections::Row>>> {
    let spec = spec_or_error(&collection)?;
    let request = crate::routes::request_from_headers(headers);
    let user = user_from_request(&state, &request).await?;
    let workspace = workspace_for(&state, &user).await?;
    Ok(Json(collections::list(&state, &spec, &workspace.id).await?))
}

pub async fn create(
    State(state): State<AppState>,
    headers: HeaderMap,
    Path(collection): Path<String>,
    Json(body): Json<Map<String, Value>>,
) -> ApiResult<(StatusCode, Json<collections::Row>)> {
    let spec = spec_or_error(&collection)?;
    let request = crate::routes::request_from_headers(headers);
    let user = user_from_request(&state, &request).await?;
    let workspace = workspace_for(&state, &user).await?;
    let row = collections::create(&state, &spec, &workspace.id, &body).await?;
    Ok((StatusCode::CREATED, Json(row)))
}

pub async fn read(
    State(state): State<AppState>,
    headers: HeaderMap,
    Path((collection, id)): Path<(String, String)>,
) -> ApiResult<Json<collections::Row>> {
    let spec = spec_or_error(&collection)?;
    let request = crate::routes::request_from_headers(headers);
    let user = user_from_request(&state, &request).await?;
    let workspace = workspace_for(&state, &user).await?;
    Ok(Json(collections::fetch(&state, &spec, &workspace.id, &id).await?))
}

pub async fn update(
    State(state): State<AppState>,
    headers: HeaderMap,
    Path((collection, id)): Path<(String, String)>,
    Json(body): Json<Map<String, Value>>,
) -> ApiResult<Json<collections::Row>> {
    let spec = spec_or_error(&collection)?;
    let request = crate::routes::request_from_headers(headers);
    let user = user_from_request(&state, &request).await?;
    let workspace = workspace_for(&state, &user).await?;
    Ok(Json(collections::update(&state, &spec, &workspace.id, &id, &body).await?))
}

pub async fn remove(
    State(state): State<AppState>,
    headers: HeaderMap,
    Path((collection, id)): Path<(String, String)>,
) -> ApiResult<StatusCode> {
    let spec = spec_or_error(&collection)?;
    let request = crate::routes::request_from_headers(headers);
    let user = user_from_request(&state, &request).await?;
    let workspace = workspace_for(&state, &user).await?;
    collections::remove(&state, &spec, &workspace.id, &id).await?;
    Ok(StatusCode::NO_CONTENT)
}

pub async fn not_found() -> ApiError {
    ApiError::not_found("Nie znaleziono zasobu.")
}
