use serde::{Deserialize, Serialize};
use serde_json::{Map, Value};

pub type Fields = Map<String, Value>;

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct User {
    pub id: String,
    pub email: String,
    pub name: String,
    pub role: String,
}

#[derive(Debug, Clone, Serialize)]
#[serde(rename_all = "camelCase")]
pub struct Workspace {
    pub id: String,
    pub name: String,
    pub slug: String,
    pub plan: String,
    pub created_at: String,
}

#[derive(Debug, Deserialize)]
pub struct TokenRequest {
    pub email: String,
    pub password: String,
}

#[derive(Debug, Serialize)]
#[serde(rename_all = "camelCase")]
pub struct TokenResponse {
    pub access: String,
    pub token_type: String,
    pub expires_in: i64,
    pub user: User,
}

#[derive(Debug, Serialize)]
pub struct Health {
    pub status: &'static str,
    pub database: &'static str,
    pub version: &'static str,
}

#[derive(Debug, Deserialize)]
pub struct RenameRequest {
    pub name: String,
}

#[derive(Debug, Deserialize)]
pub struct PromptRequest {
    pub prompt: String,
}

#[derive(Debug, Deserialize)]
pub struct StageRequest {
    pub stage: String,
    pub probability: Option<i64>,
}

#[derive(Debug, Deserialize)]
pub struct RunRequest {
    pub language: String,
    pub source: String,
}

#[derive(Debug, Serialize)]
#[serde(rename_all = "camelCase")]
pub struct RunResult {
    pub output: String,
    pub failed: bool,
    pub duration_ms: i64,
    pub exit_code: Option<i64>,
}

#[derive(Debug, Serialize)]
pub struct AssistantConfig {
    pub provider: String,
    pub model: String,
    pub configured: bool,
}

#[derive(Debug, Deserialize)]
pub struct SocketAction {
    pub action: Option<String>,
    #[serde(rename = "threadId")]
    pub thread_id: Option<String>,
    pub content: Option<String>,
}
