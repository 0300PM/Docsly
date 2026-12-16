use axum::extract::{Path, State};
use axum::http::{HeaderMap, StatusCode};
use axum::Json;
use serde_json::{json, Map, Value};

use crate::collections;
use crate::error::{ApiError, ApiResult};
use crate::models::{RenameRequest, StageRequest, Workspace};
use crate::state::{user_from_request, workspace_for, AppState};

pub async fn read(State(state): State<AppState>, headers: HeaderMap) -> ApiResult<Json<Workspace>> {
    let request = crate::routes::request_from_headers(headers);
    let user = user_from_request(&state, &request).await?;
    Ok(Json(workspace_for(&state, &user).await?))
}

pub async fn rename(
    State(state): State<AppState>,
    headers: HeaderMap,
    Json(body): Json<RenameRequest>,
) -> ApiResult<Json<Workspace>> {
    let request = crate::routes::request_from_headers(headers);
    let user = user_from_request(&state, &request).await?;
    let workspace = workspace_for(&state, &user).await?;
    let name = body.name.trim();
    if name.is_empty() {
        return Err(ApiError::invalid("Nazwa przestrzeni nie może być pusta."));
    }
    let slug = slugify(name);
    sqlx::query("UPDATE workspaces SET name = ?, slug = ? WHERE id = ?")
        .bind(name)
        .bind(&slug)
        .bind(&workspace.id)
        .execute(&state.pool)
        .await?;
    Ok(Json(workspace_for(&state, &user).await?))
}

pub fn slugify(name: &str) -> String {
    let mut slug = String::new();
    for character in name.chars().flat_map(char::to_lowercase) {
        if character.is_ascii_alphanumeric() {
            slug.push(character);
        } else if "ąćęłńóśźż".contains(character) {
            slug.push(transliterate(character));
        } else if !slug.ends_with('-') {
            slug.push('-');
        }
    }
    let slug = slug.trim_matches('-').to_string();
    if slug.is_empty() {
        "przestrzen".into()
    } else {
        slug
    }
}

fn transliterate(character: char) -> char {
    match character {
        'ą' => 'a',
        'ć' => 'c',
        'ę' => 'e',
        'ł' => 'l',
        'ń' => 'n',
        'ó' => 'o',
        'ś' => 's',
        'ź' | 'ż' => 'z',
        other => other,
    }
}

pub async fn snapshot(State(state): State<AppState>, headers: HeaderMap) -> ApiResult<Json<Value>> {
    let request = crate::routes::request_from_headers(headers);
    let user = user_from_request(&state, &request).await?;
    let workspace = workspace_for(&state, &user).await?;

    let mut payload = Map::new();
    for (name, spec) in collections::ROUTES {
        payload.insert(
            name.to_string(),
            Value::Array(
                collections::list(&state, &spec, &workspace.id)
                    .await?
                    .into_iter()
                    .map(Value::Object)
                    .collect(),
            ),
        );
    }
    Ok(Json(json!({
        "workspace": workspace,
        "user": user,
        "collections": Value::Object(payload),
    })))
}

pub async fn public_document(
    State(state): State<AppState>,
    Path(id): Path<String>,
) -> ApiResult<Json<Value>> {
    let spec = collections::spec("documents").unwrap();
    let row: Option<(String, String, String, String, i64)> = sqlx::query_as(
        "SELECT id, name, kind, content, shared FROM documents WHERE id = ?",
    )
    .bind(&id)
    .fetch_optional(&state.pool)
    .await?;
    match row {
        Some((id, name, kind, content, shared)) if shared != 0 => Ok(Json(json!({
            "id": id,
            "name": name,
            "kind": kind,
            "content": content,
        }))),
        _ => {
            let _ = spec;
            Err(ApiError::not_found("Dokument nie jest udostępniony."))
        }
    }
}

pub async fn toggle_share(
    State(state): State<AppState>,
    headers: HeaderMap,
    Path(id): Path<String>,
) -> ApiResult<Json<Value>> {
    let request = crate::routes::request_from_headers(headers);
    let user = user_from_request(&state, &request).await?;
    let workspace = workspace_for(&state, &user).await?;
    let spec = collections::spec("documents").unwrap();
    let row = collections::fetch(&state, &spec, &workspace.id, &id).await?;
    let shared = row.get("shared").and_then(Value::as_bool).unwrap_or(false);
    let mut patch = Map::new();
    patch.insert("shared".into(), Value::Bool(!shared));
    let updated = collections::update(&state, &spec, &workspace.id, &id, &patch).await?;
    Ok(Json(json!({
        "id": id,
        "shared": updated.get("shared").cloned().unwrap_or(Value::Bool(!shared)),
        "url": if !shared { Some(format!("/api/public/documents/{id}/")) } else { None },
    })))
}

pub async fn move_stage(
    State(state): State<AppState>,
    headers: HeaderMap,
    Path(id): Path<String>,
    Json(body): Json<StageRequest>,
) -> ApiResult<Json<collections::Row>> {
    let request = crate::routes::request_from_headers(headers);
    let user = user_from_request(&state, &request).await?;
    let workspace = workspace_for(&state, &user).await?;
    let spec = collections::spec("pipeline").unwrap();
    let stages = ["discovery", "proposal", "negotiation", "won", "lost"];
    if !stages.contains(&body.stage.as_str()) {
        return Err(ApiError::invalid("Nieznany etap sprzedaży."));
    }
    let mut patch = Map::new();
    patch.insert("stage".into(), Value::String(body.stage.clone()));
    let probability = body.probability.unwrap_or(match body.stage.as_str() {
        "won" => 100,
        "lost" => 0,
        "negotiation" => 70,
        "proposal" => 40,
        _ => 15,
    });
    patch.insert("probability".into(), Value::from(probability.clamp(0, 100)));
    Ok(Json(collections::update(&state, &spec, &workspace.id, &id, &patch).await?))
}

pub async fn status_ok() -> StatusCode {
    StatusCode::OK
}

#[cfg(test)]
mod tests {
    use super::slugify;

    #[test]
    fn slugifies_polish_names() {
        assert_eq!(slugify("Zespół Core"), "zespol-core");
        assert_eq!(slugify("   "), "przestrzen");
    }
}
