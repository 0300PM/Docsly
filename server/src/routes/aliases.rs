use axum::extract::{Path, State};
use axum::http::StatusCode;
use axum::Json;
use serde_json::{Map, Value};

use crate::collections::{self, Row, Spec};
use crate::error::{ApiError, ApiResult};
use crate::state::{user_from_request, workspace_for, AppState};

type Body = Map<String, Value>;

async fn scope(
    state: &AppState,
    headers: &axum::http::HeaderMap,
    name: &str,
) -> ApiResult<(Spec, String)> {
    let user = user_from_request(state, headers).await?;
    let workspace = workspace_for(state, &user).await?;
    let spec = collections::spec(name).ok_or_else(|| ApiError::not_found("Nieznana kolekcja."))?;
    Ok((spec, workspace.id))
}

macro_rules! alias {
    ($list:ident, $create:ident, $patch:ident, $delete:ident, $name:literal) => {
        pub async fn $list(
            State(state): State<AppState>,
            headers: axum::http::HeaderMap,
        ) -> ApiResult<Json<Vec<Row>>> {
            let (spec, workspace_id) = scope(&state, &headers, $name).await?;
            Ok(Json(collections::list(&state, &spec, &workspace_id).await?))
        }

        pub async fn $create(
            State(state): State<AppState>,
            headers: axum::http::HeaderMap,
            Json(body): Json<Body>,
        ) -> ApiResult<(StatusCode, Json<Row>)> {
            let (spec, workspace_id) = scope(&state, &headers, $name).await?;
            let row = collections::create(&state, &spec, &workspace_id, &body).await?;
            Ok((StatusCode::CREATED, Json(row)))
        }

        pub async fn $patch(
            State(state): State<AppState>,
            headers: axum::http::HeaderMap,
            Path(id): Path<String>,
            Json(body): Json<Body>,
        ) -> ApiResult<Json<Row>> {
            let (spec, workspace_id) = scope(&state, &headers, $name).await?;
            Ok(Json(
                collections::update(&state, &spec, &workspace_id, &id, &body).await?,
            ))
        }

        pub async fn $delete(
            State(state): State<AppState>,
            headers: axum::http::HeaderMap,
            Path(id): Path<String>,
        ) -> ApiResult<StatusCode> {
            let (spec, workspace_id) = scope(&state, &headers, $name).await?;
            collections::remove(&state, &spec, &workspace_id, &id).await?;
            Ok(StatusCode::NO_CONTENT)
        }
    };
}

alias!(notes, create_notes, patch_notes, delete_notes, "notes");
alias!(
    documents,
    create_documents,
    patch_documents,
    delete_documents,
    "documents"
);
alias!(
    contacts,
    create_contacts,
    patch_contacts,
    delete_contacts,
    "contacts"
);
alias!(
    organizations,
    create_organizations,
    patch_organizations,
    delete_organizations,
    "organizations"
);
alias!(
    pipeline,
    create_pipeline,
    patch_pipeline,
    delete_pipeline,
    "pipeline"
);
alias!(tasks, create_tasks, patch_tasks, delete_tasks, "tasks");
alias!(
    transactions,
    create_transactions,
    patch_transactions,
    delete_transactions,
    "transactions"
);
alias!(vault, create_vault, patch_vault, delete_vault, "vault");
alias!(inbox, create_inbox, patch_inbox, delete_inbox, "inbox");
alias!(
    activity,
    create_activity,
    patch_activity,
    delete_activity,
    "activity"
);
alias!(
    threads,
    create_threads,
    patch_threads,
    delete_threads,
    "threads"
);
alias!(
    messages,
    create_messages,
    patch_messages,
    delete_messages,
    "messages"
);
