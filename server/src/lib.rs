pub mod assistant;
pub mod auth;
pub mod collections;
pub mod config;
pub mod crypto;
pub mod error;
pub mod llm;
pub mod models;
pub mod routes;
pub mod state;
pub mod time;

use std::net::SocketAddr;

use axum::routing::{delete, get, patch, post};
use axum::Router;
use tower_http::compression::CompressionLayer;
use tower_http::cors::{Any, CorsLayer};

use config::{Config, API_VERSION};
use state::AppState;

pub use config::{connect, migrate};

pub async fn build_state(config: Config) -> Result<AppState, sqlx::Error> {
    let pool = connect(&config.database_path).await?;
    migrate(&pool).await?;
    let state = AppState::new(pool, config);
    bootstrap(&state).await?;
    Ok(state)
}

async fn bootstrap(state: &AppState) -> Result<(), sqlx::Error> {
    let existing: Option<(String,)> = sqlx::query_as("SELECT id FROM users LIMIT 1")
        .fetch_optional(&state.pool)
        .await?;
    if existing.is_some() {
        return Ok(());
    }
    let user_id = uuid::Uuid::new_v4().to_string();
    sqlx::query(
        "INSERT INTO users (id, email, name, role, password_hash, created_at) VALUES (?, ?, ?, ?, ?, ?)",
    )
    .bind(&user_id)
    .bind(&state.config.bootstrap_email)
    .bind("Deweloper")
    .bind("owner")
    .bind(crypto::hash_password(&state.config.bootstrap_password))
    .bind(time::now_iso())
    .execute(&state.pool)
    .await?;
    sqlx::query("INSERT INTO workspaces (id, owner_id, created_at) VALUES (?, ?, ?)")
        .bind(uuid::Uuid::new_v4().to_string())
        .bind(&user_id)
        .bind(time::now_iso())
        .execute(&state.pool)
        .await?;
    Ok(())
}

pub fn app(state: AppState) -> Router {
    let origins = state.config.allowed_origins.clone();
    let cors = if origins.iter().any(|origin| origin == "*") {
        CorsLayer::new()
            .allow_origin(Any)
            .allow_methods(Any)
            .allow_headers(Any)
    } else {
        CorsLayer::new()
            .allow_origin(
                origins
                    .iter()
                    .filter_map(|origin| origin.parse::<axum::http::HeaderValue>().ok())
                    .collect::<Vec<_>>(),
            )
            .allow_methods(Any)
            .allow_headers(Any)
    };

    Router::new()
        .route("/api/health/", get(routes::system::health))
        .route("/api/auth/token/", post(routes::auth::token))
        .route("/api/auth/me/", get(routes::auth::me))
        .route(
            "/api/workspace/",
            get(routes::workspace::read).patch(routes::workspace::rename),
        )
        .route("/api/workspace/snapshot/", get(routes::workspace::snapshot))
        .route(
            "/api/public/documents/{id}/",
            get(routes::workspace::public_document),
        )
        .route("/api/chat/config/", get(routes::chat::config))
        .route("/api/chat/threads/{id}/stream/", post(routes::chat::stream))
        .route(
            "/api/chat/snippets/",
            get(routes::chat::list_snippets).post(routes::chat::create_snippet),
        )
        .route(
            "/api/chat/snippets/{id}/",
            delete(routes::chat::delete_snippet),
        )
        .route("/api/sandbox/run/", post(routes::sandbox::run))
        .route("/api/sandbox/config/", get(routes::sandbox::config))
        .route(
            "/api/collections/{collection}/",
            get(routes::collections::list).post(routes::collections::create),
        )
        .route(
            "/api/collections/{collection}/{id}/",
            get(routes::collections::read)
                .patch(routes::collections::update)
                .delete(routes::collections::remove),
        )
        .route(
            "/api/documents/{id}/share/",
            post(routes::workspace::toggle_share),
        )
        .route(
            "/api/crm/pipeline/{id}/stage/",
            patch(routes::workspace::move_stage),
        )
        .route("/ws/presence/", get(routes::sockets::presence))
        .route("/ws/threads/{id}/", get(routes::sockets::thread))
        .fallback(get(routes::collections::not_found))
        .layer(CompressionLayer::new())
        .layer(cors)
        .with_state(state)
}

pub fn version() -> &'static str {
    API_VERSION
}

pub async fn serve(config: Config) -> anyhow_free::Result<()> {
    let addr: SocketAddr = config.addr();
    let state = build_state(config).await?;
    let listener = tokio::net::TcpListener::bind(addr).await?;
    tracing::info!("Docsly API {API_VERSION} na http://{addr}");
    axum::serve(
        listener,
        app(state).into_make_service_with_connect_info::<SocketAddr>(),
    )
    .with_graceful_shutdown(shutdown())
    .await?;
    Ok(())
}

async fn shutdown() {
    let _ = tokio::signal::ctrl_c().await;
}

mod anyhow_free {
    pub type Result<T> = std::result::Result<T, Box<dyn std::error::Error + Send + Sync>>;
}
