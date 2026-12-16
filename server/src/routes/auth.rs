use axum::extract::State;
use axum::Json;

use crate::error::{ApiError, ApiResult};
use crate::models::{TokenRequest, TokenResponse, User};
use crate::state::{user_from_request, AppState};

pub async fn token(
    State(state): State<AppState>,
    Json(body): Json<TokenRequest>,
) -> ApiResult<Json<TokenResponse>> {
    let row: Option<(String, String, String, String, String)> =
        sqlx::query_as("SELECT id, email, name, role, password_hash FROM users WHERE email = ?")
            .bind(body.email.trim().to_lowercase())
            .fetch_optional(&state.pool)
            .await?;

    let (id, email, name, role, password_hash) =
        row.ok_or_else(|| ApiError::unauthorized("Nieprawidłowe dane logowania."))?;
    if !crate::crypto::verify_password(&body.password, &password_hash) {
        return Err(ApiError::unauthorized("Nieprawidłowe dane logowania."));
    }

    let user = User {
        id,
        email,
        name,
        role,
    };
    let (access, expires_in) = crate::auth::issue(&state, &user);
    Ok(Json(TokenResponse {
        access,
        token_type: "bearer".into(),
        expires_in,
        user,
    }))
}

pub async fn me(
    State(state): State<AppState>,
    headers: axum::http::HeaderMap,
) -> ApiResult<Json<User>> {
    let user = user_from_request(&state, &headers).await?;
    Ok(Json(user))
}
