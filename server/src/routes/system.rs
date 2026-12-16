use axum::extract::State;
use axum::Json;

use crate::error::ApiResult;
use crate::models::Health;
use crate::state::AppState;

pub async fn health(State(state): State<AppState>) -> ApiResult<Json<Health>> {
    let database = match sqlx::query_scalar::<_, i64>("SELECT 1")
        .fetch_one(&state.pool)
        .await
    {
        Ok(_) => "up",
        Err(_) => "down",
    };
    Ok(Json(Health {
        status: "ok",
        database,
        version: crate::config::API_VERSION,
    }))
}
