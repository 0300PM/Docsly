use std::convert::Infallible;

use axum::extract::{Path, State};
use axum::response::sse::{Event, KeepAlive, Sse};
use axum::response::IntoResponse;
use axum::Json;
use serde_json::{json, Map, Value};

use crate::assistant::{self, ChunkStream};
use crate::collections::{self, Row};
use crate::error::{ApiError, ApiResult};
use crate::models::{AssistantConfig, PromptRequest};
use crate::state::{user_from_request, workspace_for, AppState};

struct StreamState {
    state: AppState,
    thread_id: String,
    workspace_id: String,
    answer: ChunkStream,
    buffer: String,
    finished: bool,
}

pub async fn config(
    State(state): State<AppState>,
    headers: axum::http::HeaderMap,
) -> ApiResult<Json<AssistantConfig>> {
    let user = user_from_request(&state, &headers).await?;
    workspace_for(&state, &user).await?;
    let provider = assistant::resolve(&state.config);
    Ok(Json(AssistantConfig {
        provider: provider.id().to_string(),
        model: provider.model().to_string(),
        configured: provider.configured(),
    }))
}

pub async fn stream(
    State(state): State<AppState>,
    headers: axum::http::HeaderMap,
    Path(thread_id): Path<String>,
    Json(body): Json<PromptRequest>,
) -> ApiResult<impl IntoResponse> {
    let user = user_from_request(&state, &headers).await?;
    let workspace = workspace_for(&state, &user).await?;
    let prompt = body.prompt.trim().to_string();
    if prompt.is_empty() {
        return Err(ApiError::invalid("Treść wiadomości nie może być pusta."));
    }

    let thread_spec = collections::spec("threads").unwrap();
    let message_spec = collections::spec("messages").unwrap();
    let thread = collections::fetch(&state, &thread_spec, &workspace.id, &thread_id).await?;
    let provider = assistant::resolve(&state.config);

    let mut history: Vec<(String, String)> = Vec::new();
    let mut user_message = Map::new();
    user_message.insert("threadId".into(), Value::String(thread_id.clone()));
    user_message.insert("role".into(), Value::String("user".into()));
    user_message.insert("content".into(), Value::String(prompt.clone()));
    collections::create(&state, &message_spec, &workspace.id, &user_message).await?;

    let existing = collections::list(&state, &message_spec, &workspace.id).await?;
    for message in &existing {
        if message.get("threadId").and_then(Value::as_str) != Some(thread_id.as_str()) {
            continue;
        }
        let role = message
            .get("role")
            .and_then(Value::as_str)
            .unwrap_or("user");
        let content = message
            .get("content")
            .and_then(Value::as_str)
            .unwrap_or_default();
        history.push((role.to_string(), content.to_string()));
    }

    let thread_title = thread
        .get("title")
        .and_then(Value::as_str)
        .unwrap_or_default();
    if thread_title == "Nowa rozmowa" {
        let title = prompt.chars().take(60).collect::<String>();
        let mut patch = Map::new();
        patch.insert("title".into(), Value::String(title));
        let _ = collections::update(&state, &thread_spec, &workspace.id, &thread_id, &patch).await;
    }

    let answer = assistant::answer(&provider, &history);
    let stream = futures_util::stream::unfold(
        StreamState {
            state,
            thread_id,
            workspace_id: workspace.id.clone(),
            answer,
            buffer: String::new(),
            finished: false,
        },
        |mut current| async move {
            if current.finished {
                return None;
            }
            if let Some(chunk) = futures_util::StreamExt::next(&mut current.answer).await {
                current.buffer.push_str(&chunk);
                let payload = json!({ "type": "chunk", "text": chunk });
                return Some((
                    Ok::<Event, Infallible>(Event::default().data(payload.to_string())),
                    current,
                ));
            }
            current.finished = true;
            let spec = collections::spec("messages").unwrap();
            let mut reply = Map::new();
            reply.insert("threadId".into(), Value::String(current.thread_id.clone()));
            reply.insert("role".into(), Value::String("assistant".into()));
            reply.insert("content".into(), Value::String(current.buffer.clone()));
            let payload =
                match collections::create(&current.state, &spec, &current.workspace_id, &reply)
                    .await
                {
                    Ok(row) => json!({ "type": "done", "message": row }),
                    Err(error) => json!({ "type": "error", "detail": error.detail }),
                };
            Some((
                Ok::<Event, Infallible>(Event::default().data(payload.to_string())),
                current,
            ))
        },
    );

    Ok(Sse::new(stream).keep_alive(KeepAlive::default()))
}

pub async fn list_snippets(
    State(state): State<AppState>,
    headers: axum::http::HeaderMap,
) -> ApiResult<Json<Vec<Row>>> {
    let user = user_from_request(&state, &headers).await?;
    let workspace = workspace_for(&state, &user).await?;
    let spec = collections::spec("snippets").unwrap();
    Ok(Json(collections::list(&state, &spec, &workspace.id).await?))
}

pub async fn create_snippet(
    State(state): State<AppState>,
    headers: axum::http::HeaderMap,
    Json(body): Json<Map<String, Value>>,
) -> ApiResult<Json<Row>> {
    let user = user_from_request(&state, &headers).await?;
    let workspace = workspace_for(&state, &user).await?;
    let spec = collections::spec("snippets").unwrap();
    Ok(Json(
        collections::create(&state, &spec, &workspace.id, &body).await?,
    ))
}

pub async fn delete_snippet(
    State(state): State<AppState>,
    headers: axum::http::HeaderMap,
    Path(id): Path<String>,
) -> ApiResult<axum::http::StatusCode> {
    let user = user_from_request(&state, &headers).await?;
    let workspace = workspace_for(&state, &user).await?;
    let spec = collections::spec("snippets").unwrap();
    collections::remove(&state, &spec, &workspace.id, &id).await?;
    Ok(axum::http::StatusCode::NO_CONTENT)
}
