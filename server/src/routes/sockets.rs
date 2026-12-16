use axum::extract::ws::{Message, WebSocket, WebSocketUpgrade};
use axum::extract::{Path, Query, State};
use axum::response::Response;
use serde_json::{json, Map, Value};

use crate::collections;
use crate::models::SocketAction;
use crate::state::{user_from_token, workspace_for, AppState};

pub async fn presence(
    State(state): State<AppState>,
    Query(params): Query<std::collections::HashMap<String, String>>,
    upgrade: WebSocketUpgrade,
) -> Response {
    let token = params.get("token").cloned().unwrap_or_default();
    upgrade.on_upgrade(move |socket| presence_loop(state, socket, token, None))
}

pub async fn thread(
    State(state): State<AppState>,
    Path(thread_id): Path<String>,
    Query(params): Query<std::collections::HashMap<String, String>>,
    upgrade: WebSocketUpgrade,
) -> Response {
    let token = params.get("token").cloned().unwrap_or_default();
    upgrade.on_upgrade(move |socket| presence_loop(state, socket, token, Some(thread_id)))
}

async fn presence_loop(
    state: AppState,
    mut socket: WebSocket,
    token: String,
    thread_id: Option<String>,
) {
    if token.is_empty() {
        let _ = socket.send(Message::Close(None)).await;
        return;
    }
    let Ok(user) = user_from_token(&state, &token).await else {
        let _ = socket
            .send(Message::Text(
                json!({ "type": "error", "detail": "Brak autoryzacji." })
                    .to_string()
                    .into(),
            ))
            .await;
        let _ = socket.send(Message::Close(None)).await;
        return;
    };
    let Ok(workspace) = workspace_for(&state, &user).await else {
        let _ = socket.send(Message::Close(None)).await;
        return;
    };

    let threads = collections::spec("threads").unwrap();
    let messages = collections::spec("messages").unwrap();

    if let Some(id) = &thread_id {
        if collections::fetch(&state, &threads, &workspace.id, id)
            .await
            .is_err()
        {
            let _ = socket.send(Message::Close(None)).await;
            return;
        }
        if let Ok(history) = collections::list(&state, &messages, &workspace.id).await {
            for message in history {
                if message.get("threadId").and_then(Value::as_str) != Some(id.as_str()) {
                    continue;
                }
                let payload = json!({ "type": "message", "message": message });
                if socket
                    .send(Message::Text(payload.to_string().into()))
                    .await
                    .is_err()
                {
                    return;
                }
            }
        }
    } else {
        let payload = json!({ "type": "ready", "user": user.email });
        if socket
            .send(Message::Text(payload.to_string().into()))
            .await
            .is_err()
        {
            return;
        }
    }

    while let Some(Ok(message)) = futures_util::StreamExt::next(&mut socket).await {
        let Message::Text(text) = message else {
            continue;
        };
        let Ok(action) = serde_json::from_str::<SocketAction>(&text) else {
            continue;
        };
        match action.action.as_deref() {
            Some("ping") => {
                let payload = json!({ "type": "pong", "at": crate::time::now_epoch() });
                let _ = socket.send(Message::Text(payload.to_string().into())).await;
            }
            Some("subscribe") => {
                let owned = match &action.thread_id {
                    Some(id) => collections::fetch(&state, &threads, &workspace.id, id)
                        .await
                        .is_ok(),
                    None => false,
                };
                let payload = if owned {
                    json!({ "type": "subscribed", "threadId": action.thread_id })
                } else {
                    json!({ "type": "error", "detail": "Brak dostępu do rozmowy." })
                };
                let _ = socket.send(Message::Text(payload.to_string().into())).await;
            }
            _ => {
                let Some(id) = thread_id.clone() else {
                    continue;
                };
                let content = action.content.unwrap_or_default().trim().to_string();
                if content.is_empty() {
                    continue;
                }
                let mut input = Map::new();
                input.insert("threadId".into(), Value::String(id));
                input.insert("role".into(), Value::String("user".into()));
                input.insert("content".into(), Value::String(content));
                if let Ok(row) = collections::create(&state, &messages, &workspace.id, &input).await
                {
                    let payload = json!({ "type": "message", "message": row });
                    let _ = socket.send(Message::Text(payload.to_string().into())).await;
                }
            }
        }
    }
}
