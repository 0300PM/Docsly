use std::path::PathBuf;

use axum::body::Body;
use axum::http::{Request, StatusCode};
use docsly_api::config::Config;
use docsly_api::state::AppState;
use http_body_util::BodyExt;
use serde_json::{json, Value};
use tower::ServiceExt;

async fn state() -> (AppState, PathBuf) {
    let path = std::env::temp_dir().join(format!("docsly-test-{}.db", uuid::Uuid::new_v4()));
    let config = Config {
        database_path: path.clone(),
        secret_key: "test-secret-key-long-enough".into(),
        assistant_provider: "custom".into(),
        sandbox_enabled: false,
        ..Config::placeholder()
    };
    let state = docsly_api::build_state(config).await.expect("state");
    (state, path)
}

async fn call(state: &AppState, request: Request<Body>) -> (StatusCode, Value) {
    let response = docsly_api::app(state.clone())
        .oneshot(request)
        .await
        .expect("response");
    let status = response.status();
    let bytes = response
        .into_body()
        .collect()
        .await
        .expect("body")
        .to_bytes();
    let value = serde_json::from_slice(&bytes).unwrap_or(Value::Null);
    (status, value)
}

async fn token(state: &AppState) -> String {
    let body = json!({ "email": "dev@docsly.local", "password": "docsly-dev" }).to_string();
    let request = Request::post("/api/auth/token/")
        .header("content-type", "application/json")
        .body(Body::from(body))
        .expect("request");
    let (status, value) = call(state, request).await;
    assert_eq!(status, StatusCode::OK, "{value}");
    value["access"].as_str().expect("token").to_string()
}

fn authed(method: &str, uri: &str, token: &str, body: Option<Value>) -> Request<Body> {
    let builder = Request::builder()
        .method(method)
        .uri(uri)
        .header("authorization", format!("Bearer {token}"))
        .header("content-type", "application/json");
    match body {
        Some(value) => builder
            .body(Body::from(value.to_string()))
            .expect("request"),
        None => builder.body(Body::empty()).expect("request"),
    }
}

fn note(id: &str) -> Value {
    json!({
        "id": id,
        "createdAt": "2026-01-01T10:00:00Z",
        "updatedAt": "2026-01-01T10:00:00Z",
        "title": "Test",
        "body": "Treść",
        "tags": ["a"],
        "pinned": false,
        "folder": "Notatki",
    })
}

#[tokio::test]
async fn health_reports_database() {
    let (state, path) = state().await;
    let request = Request::get("/api/health/").body(Body::empty()).unwrap();
    let (status, value) = call(&state, request).await;
    assert_eq!(status, StatusCode::OK);
    assert_eq!(value["status"], "ok");
    assert_eq!(value["database"], "up");
    assert_eq!(value["version"], "3.0.0");
    let _ = tokio::fs::remove_file(path).await;
}

#[tokio::test]
async fn requests_without_token_are_rejected() {
    let (state, path) = state().await;
    let request = Request::get("/api/collections/notes/")
        .body(Body::empty())
        .unwrap();
    let (status, _) = call(&state, request).await;
    assert_eq!(status, StatusCode::UNAUTHORIZED);
    let _ = tokio::fs::remove_file(path).await;
}

#[tokio::test]
async fn notes_round_trip() {
    let (state, path) = state().await;
    let token = token(&state).await;
    let id = uuid::Uuid::new_v4().to_string();

    let (status, created) = call(
        &state,
        authed("POST", "/api/collections/notes/", &token, Some(note(&id))),
    )
    .await;
    assert_eq!(status, StatusCode::CREATED, "{created}");
    assert_eq!(created["title"], "Test");
    assert_eq!(created["tags"], json!(["a"]));

    let (status, patched) = call(
        &state,
        authed(
            "PATCH",
            &format!("/api/collections/notes/{id}/"),
            &token,
            Some(json!({ "title": "Zmiana", "pinned": true })),
        ),
    )
    .await;
    assert_eq!(status, StatusCode::OK, "{patched}");
    assert_eq!(patched["title"], "Zmiana");
    assert_eq!(patched["pinned"], true);
    assert_eq!(patched["body"], "Treść");

    let (_, listed) = call(
        &state,
        authed("GET", "/api/collections/notes/", &token, None),
    )
    .await;
    assert_eq!(listed.as_array().map(Vec::len), Some(1));

    let (status, _) = call(
        &state,
        authed(
            "DELETE",
            &format!("/api/collections/notes/{id}/"),
            &token,
            None,
        ),
    )
    .await;
    assert_eq!(status, StatusCode::NO_CONTENT);
    let (_, listed) = call(
        &state,
        authed("GET", "/api/collections/notes/", &token, None),
    )
    .await;
    assert_eq!(listed.as_array().map(Vec::len), Some(0));
    let _ = tokio::fs::remove_file(path).await;
}

#[tokio::test]
async fn workspace_rename_builds_slug() {
    let (state, path) = state().await;
    let token = token(&state).await;
    let (status, value) = call(
        &state,
        authed(
            "PATCH",
            "/api/workspace/",
            &token,
            Some(json!({ "name": "Zespół Core" })),
        ),
    )
    .await;
    assert_eq!(status, StatusCode::OK, "{value}");
    assert_eq!(value["slug"], "zespol-core");
    let _ = tokio::fs::remove_file(path).await;
}

#[tokio::test]
async fn pipeline_stage_move_keeps_value() {
    let (state, path) = state().await;
    let token = token(&state).await;
    let id = uuid::Uuid::new_v4().to_string();
    let payload = json!({
        "id": id,
        "title": "Wdrożenie",
        "value": 12000,
        "stage": "discovery",
        "probability": 15,
        "notes": "",
    });
    let (status, _) = call(
        &state,
        authed("POST", "/api/collections/pipeline/", &token, Some(payload)),
    )
    .await;
    assert_eq!(status, StatusCode::CREATED);

    let (status, moved) = call(
        &state,
        authed(
            "PATCH",
            &format!("/api/crm/pipeline/{id}/stage/"),
            &token,
            Some(json!({ "stage": "won", "probability": 100 })),
        ),
    )
    .await;
    assert_eq!(status, StatusCode::OK, "{moved}");
    assert_eq!(moved["stage"], "won");
    assert_eq!(moved["value"], json!(12000.0));
    let _ = tokio::fs::remove_file(path).await;
}

#[tokio::test]
async fn vault_secret_is_encrypted_at_rest() {
    let (state, path) = state().await;
    let token = token(&state).await;
    let id = uuid::Uuid::new_v4().to_string();
    let payload = json!({ "id": id, "service": "GitHub", "login": "dev", "secret": "hunter2" });
    let (status, created) = call(
        &state,
        authed("POST", "/api/collections/vault/", &token, Some(payload)),
    )
    .await;
    assert_eq!(status, StatusCode::CREATED, "{created}");
    assert_eq!(created["secret"], "hunter2");

    let stored: String = sqlx::query_scalar("SELECT secret FROM vault_entries WHERE id = ?")
        .bind(&id)
        .fetch_one(&state.pool)
        .await
        .unwrap();
    assert!(stored.starts_with("v1:"));
    assert!(!stored.contains("hunter2"));
    let _ = tokio::fs::remove_file(path).await;
}

#[tokio::test]
async fn assistant_config_reports_provider() {
    let (state, path) = state().await;
    let token = token(&state).await;
    let (status, value) = call(&state, authed("GET", "/api/chat/config/", &token, None)).await;
    assert_eq!(status, StatusCode::OK);
    assert_eq!(value["provider"], "custom");
    assert_eq!(value["configured"], false);
    let _ = tokio::fs::remove_file(path).await;
}

#[tokio::test]
async fn blank_prompt_is_rejected() {
    let (state, path) = state().await;
    let token = token(&state).await;
    let thread = uuid::Uuid::new_v4().to_string();
    let (status, _) = call(
        &state,
        authed(
            "POST",
            "/api/collections/threads/",
            &token,
            Some(
                json!({ "id": thread, "title": "Nowa rozmowa", "model": "google/gemma-4-12b-it" }),
            ),
        ),
    )
    .await;
    assert_eq!(status, StatusCode::CREATED);

    let (status, _) = call(
        &state,
        authed(
            "POST",
            &format!("/api/chat/threads/{thread}/stream/"),
            &token,
            Some(json!({ "prompt": "   " })),
        ),
    )
    .await;
    assert_eq!(status, StatusCode::UNPROCESSABLE_ENTITY);

    let (_, messages) = call(
        &state,
        authed("GET", "/api/collections/messages/", &token, None),
    )
    .await;
    assert_eq!(messages, json!([]));
    let _ = tokio::fs::remove_file(path).await;
}

#[tokio::test]
async fn demo_mode_answers_without_provider() {
    let (state, path) = state().await;
    let token = token(&state).await;
    let thread = uuid::Uuid::new_v4().to_string();
    call(
        &state,
        authed(
            "POST",
            "/api/collections/threads/",
            &token,
            Some(
                json!({ "id": thread, "title": "Nowa rozmowa", "model": "google/gemma-4-12b-it" }),
            ),
        ),
    )
    .await;

    let response = docsly_api::app(state.clone())
        .oneshot(authed(
            "POST",
            &format!("/api/chat/threads/{thread}/stream/"),
            &token,
            Some(json!({ "prompt": "Cześć" })),
        ))
        .await
        .unwrap();
    assert_eq!(response.status(), StatusCode::OK);
    let body = String::from_utf8(
        response
            .into_body()
            .collect()
            .await
            .expect("body")
            .to_bytes()
            .to_vec(),
    )
    .unwrap();
    assert!(
        body.contains("Tryb demonstracyjny. Otrzymano: Cześć"),
        "{body}"
    );
    assert!(body.contains("\"type\":\"done\""), "{body}");

    let (_, messages) = call(
        &state,
        authed("GET", "/api/collections/messages/", &token, None),
    )
    .await;
    assert_eq!(messages.as_array().map(Vec::len), Some(2));
    let _ = tokio::fs::remove_file(path).await;
}

#[tokio::test]
async fn documents_can_be_shared_publicly() {
    let (state, path) = state().await;
    let token = token(&state).await;
    let id = uuid::Uuid::new_v4().to_string();
    call(
        &state,
        authed(
            "POST",
            "/api/collections/documents/",
            &token,
            Some(json!({ "id": id, "name": "Umowa", "kind": "doc", "content": "Treść" })),
        ),
    )
    .await;

    let (status, _) = call(
        &state,
        Request::get(format!("/api/public/documents/{id}/"))
            .body(Body::empty())
            .unwrap(),
    )
    .await;
    assert_eq!(status, StatusCode::NOT_FOUND);

    let (status, _) = call(
        &state,
        authed("POST", &format!("/api/documents/{id}/share/"), &token, None),
    )
    .await;
    assert_eq!(status, StatusCode::OK);

    let (status, value) = call(
        &state,
        Request::get(format!("/api/public/documents/{id}/"))
            .body(Body::empty())
            .unwrap(),
    )
    .await;
    assert_eq!(status, StatusCode::OK);
    assert_eq!(value["name"], "Umowa");
    let _ = tokio::fs::remove_file(path).await;
}

#[tokio::test]
async fn invalid_payload_is_rejected() {
    let (state, path) = state().await;
    let token = token(&state).await;
    let (status, _) = call(
        &state,
        authed(
            "POST",
            "/api/collections/contacts/",
            &token,
            Some(json!({ "name": "" })),
        ),
    )
    .await;
    assert_eq!(status, StatusCode::UNPROCESSABLE_ENTITY);

    let (status, _) = call(
        &state,
        authed("GET", "/api/collections/nieznana/", &token, None),
    )
    .await;
    assert_eq!(status, StatusCode::NOT_FOUND);
    let _ = tokio::fs::remove_file(path).await;
}
