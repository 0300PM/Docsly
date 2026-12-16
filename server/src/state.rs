use std::collections::HashMap;
use std::sync::{Arc, Mutex};

use axum::extract::{Request, State};
use axum::http::StatusCode;
use axum::middleware::Next;
use axum::response::Response;
use serde_json::Value;
use sqlx::sqlite::SqlitePoolOptions;
use sqlx::SqlitePool;

use crate::config::Config;
use crate::error::{ApiError, ApiResult};
use crate::models::{User, Workspace};

#[derive(Clone)]
pub struct AppState {
    pub pool: SqlitePool,
    pub config: Arc<Config>,
    pub client: reqwest::Client,
    pub buckets: Arc<Mutex<HashMap<String, (u64, u32)>>>,
}

impl AppState {
    pub fn placeholder() -> Self {
        let options = sqlx::sqlite::SqliteConnectOptions::new().filename(":memory:");
        let pool = SqlitePoolOptions::new()
            .max_connections(1)
            .connect_lazy_with(options);
        Self::new(pool, Config::placeholder())
    }

    pub fn new(pool: SqlitePool, config: Config) -> Self {
        Self {
            pool,
            config: Arc::new(config),
            client: reqwest::Client::new(),
            buckets: Arc::new(Mutex::new(HashMap::new())),
        }
    }
}

pub async fn user_from_request(
    state: &AppState,
    headers: &axum::http::HeaderMap,
) -> ApiResult<User> {
    let header = headers
        .get(axum::http::header::AUTHORIZATION)
        .and_then(|value| value.to_str().ok())
        .and_then(|value| value.strip_prefix("Bearer "))
        .map(str::to_string);

    let token = header.ok_or_else(|| ApiError::unauthorized("Wymagane uwierzytelnienie."))?;

    user_from_token(state, &token).await
}

pub async fn user_from_token(state: &AppState, token: &str) -> ApiResult<User> {
    let claims = crate::auth::decode(state, token)
        .map_err(|_| ApiError::unauthorized("Nieprawidłowy lub wygasły token."))?;
    let row: Option<(String, String, String, String)> =
        sqlx::query_as("SELECT id, email, name, role FROM users WHERE id = ?")
            .bind(&claims.sub)
            .fetch_optional(&state.pool)
            .await?;
    let (id, email, name, role) =
        row.ok_or_else(|| ApiError::unauthorized("Konto nie istnieje."))?;
    Ok(User {
        id,
        email,
        name,
        role,
    })
}

pub async fn workspace_for(state: &AppState, user: &User) -> ApiResult<Workspace> {
    if let Some(workspace) = find_workspace(&state.pool, &user.id).await? {
        return Ok(workspace);
    }
    let id = uuid::Uuid::new_v4().to_string();
    sqlx::query("INSERT INTO workspaces (id, owner_id, created_at) VALUES (?, ?, ?)")
        .bind(&id)
        .bind(&user.id)
        .bind(crate::time::now_iso())
        .execute(&state.pool)
        .await?;
    find_workspace(&state.pool, &user.id)
        .await?
        .ok_or_else(|| ApiError::not_found("Brak przestrzeni."))
}

pub async fn find_workspace(pool: &SqlitePool, owner_id: &str) -> ApiResult<Option<Workspace>> {
    let row: Option<(String, String, String, String, String)> = sqlx::query_as(
        "SELECT id, name, slug, plan, created_at FROM workspaces WHERE owner_id = ? LIMIT 1",
    )
    .bind(owner_id)
    .fetch_optional(pool)
    .await?;
    Ok(row.map(|(id, name, slug, plan, created_at)| Workspace {
        id,
        name,
        slug,
        plan,
        created_at,
    }))
}

pub async fn rate_limit(State(state): State<AppState>, request: Request, next: Next) -> Response {
    let limit = 600;
    let key = request
        .extensions()
        .get::<axum::extract::ConnectInfo<std::net::SocketAddr>>()
        .map(|info| info.0.ip().to_string())
        .unwrap_or_else(|| "local".into());
    let now = crate::time::now_epoch() as u64;
    let allowed = {
        let mut buckets = state
            .buckets
            .lock()
            .unwrap_or_else(|error| error.into_inner());
        let entry = buckets.entry(key).or_insert((now, 0));
        if now.saturating_sub(entry.0) > 60 {
            *entry = (now, 0);
        }
        if entry.1 >= limit {
            false
        } else {
            entry.1 += 1;
            true
        }
    };
    if allowed {
        next.run(request).await
    } else {
        let body = serde_json::json!({ "detail": "Zbyt wiele żądań. Spróbuj za chwilę." });
        (StatusCode::TOO_MANY_REQUESTS, axum::Json(body)).into_response()
    }
}

use axum::response::IntoResponse;

pub fn json_ok<T: serde::Serialize>(value: T) -> Value {
    serde_json::to_value(value).unwrap_or(Value::Null)
}
