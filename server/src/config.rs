use std::collections::HashMap;
use std::net::SocketAddr;
use std::path::PathBuf;
use std::time::Duration;

use sqlx::sqlite::{SqliteConnectOptions, SqliteJournalMode, SqlitePool, SqlitePoolOptions};

pub const API_VERSION: &str = "3.0.0";
pub const SYSTEM_PROMPT: &str = "Jesteś asystentem w przestrzeni roboczej Docsly. Odpowiadaj zwięźle, po polsku, z naciskiem na praktyczne kroki dla programistów i pracy biurowej.";
pub const DEMO_PREFIX: &str = "Tryb demonstracyjny. Otrzymano: ";
pub const DEFAULT_PISTON_URL: &str = "http://localhost:2000";
pub const DEFAULT_ORIGINS: [&str; 5] = [
    "http://localhost:1420",
    "http://tauri.localhost",
    "https://tauri.localhost",
    "http://localhost:5173",
    "http://127.0.0.1:5173",
];

#[derive(Clone, Debug)]
pub struct Config {
    pub port: u16,
    pub database_path: PathBuf,
    pub secret_key: String,
    pub vault_secret: String,
    pub bootstrap_email: String,
    pub bootstrap_password: String,
    pub assistant_provider: String,
    pub assistant_provider_url: String,
    pub assistant_api_key: String,
    pub assistant_model: String,
    pub piston_url: String,
    pub sandbox_enabled: bool,
    pub allowed_origins: Vec<String>,
    pub access_token_ttl_minutes: i64,
    pub static_dir: Option<PathBuf>,
}

impl Config {
    pub fn from_env() -> Self {
        let env = std::env::vars().collect::<HashMap<_, _>>();
        let read = |key: &str| {
            env.get(&format!("DOCSLY_{key}"))
                .map(|value| value.trim().to_string())
                .filter(|value| !value.is_empty())
        };

        Self {
            port: read("PORT")
                .and_then(|value| value.parse().ok())
                .unwrap_or(8000),
            database_path: read("DATABASE_PATH")
                .map(PathBuf::from)
                .unwrap_or_else(|| PathBuf::from("var/docsly.db")),
            secret_key: read("SECRET_KEY").unwrap_or_else(|| "dev-insecure-key-change-me".into()),
            vault_secret: read("VAULT_SECRET").unwrap_or_default(),
            bootstrap_email: read("BOOTSTRAP_EMAIL").unwrap_or_else(|| "dev@docsly.local".into()),
            bootstrap_password: read("BOOTSTRAP_PASSWORD").unwrap_or_else(|| "docsly-dev".into()),
            assistant_provider: read("ASSISTANT_PROVIDER").unwrap_or_else(|| "gemma".into()),
            assistant_provider_url: read("ASSISTANT_PROVIDER_URL").unwrap_or_default(),
            assistant_api_key: read("ASSISTANT_API_KEY").unwrap_or_default(),
            assistant_model: read("ASSISTANT_MODEL").unwrap_or_default(),
            piston_url: read("PISTON_URL").unwrap_or_else(|| DEFAULT_PISTON_URL.into()),
            sandbox_enabled: read("SANDBOX_ENABLED")
                .map(|v| v != "false")
                .unwrap_or(true),
            allowed_origins: read("ALLOWED_ORIGINS")
                .map(|value| {
                    value
                        .split(',')
                        .map(str::trim)
                        .map(str::to_string)
                        .collect()
                })
                .unwrap_or_else(|| DEFAULT_ORIGINS.iter().map(|o| o.to_string()).collect()),
            access_token_ttl_minutes: read("ACCESS_TOKEN_TTL_MINUTES")
                .and_then(|value| value.parse().ok())
                .unwrap_or(60),
            static_dir: read("STATIC_DIR").map(PathBuf::from),
        }
    }

    pub fn placeholder() -> Self {
        Self {
            port: 0,
            database_path: PathBuf::from(":memory:"),
            secret_key: "placeholder-key".into(),
            vault_secret: String::new(),
            bootstrap_email: "dev@docsly.local".into(),
            bootstrap_password: "docsly-dev".into(),
            assistant_provider: "custom".into(),
            assistant_provider_url: String::new(),
            assistant_api_key: String::new(),
            assistant_model: String::new(),
            piston_url: DEFAULT_PISTON_URL.into(),
            sandbox_enabled: false,
            allowed_origins: Vec::new(),
            access_token_ttl_minutes: 60,
            static_dir: None,
        }
    }

    pub fn addr(&self) -> SocketAddr {
        SocketAddr::from(([0, 0, 0, 0], self.port))
    }

    pub fn secret(&self) -> &str {
        &self.secret_key
    }

    pub fn vault_key(&self) -> &str {
        if self.vault_secret.is_empty() {
            &self.secret_key
        } else {
            &self.vault_secret
        }
    }
}

pub async fn connect(database_path: &PathBuf) -> Result<SqlitePool, sqlx::Error> {
    if let Some(parent) = database_path.parent() {
        let _ = tokio::fs::create_dir_all(parent).await;
    }
    let options = SqliteConnectOptions::new()
        .filename(database_path)
        .create_if_missing(true)
        .journal_mode(SqliteJournalMode::Wal)
        .busy_timeout(Duration::from_secs(5))
        .foreign_keys(true)
        .synchronous(sqlx::sqlite::SqliteSynchronous::Normal);

    SqlitePoolOptions::new()
        .max_connections(8)
        .connect_with(options)
        .await
}

pub async fn migrate(pool: &SqlitePool) -> Result<(), sqlx::Error> {
    sqlx::query(SCHEMA).execute(pool).await?;
    Ok(())
}

const SCHEMA: &str = r#"
CREATE TABLE IF NOT EXISTS users (
    id TEXT PRIMARY KEY NOT NULL,
    email TEXT NOT NULL UNIQUE,
    name TEXT NOT NULL DEFAULT 'Deweloper',
    role TEXT NOT NULL DEFAULT 'owner',
    password_hash TEXT NOT NULL,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS workspaces (
    id TEXT PRIMARY KEY NOT NULL,
    owner_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    name TEXT NOT NULL DEFAULT 'Moja przestrzeń',
    slug TEXT NOT NULL DEFAULT 'moja-przestrzen',
    plan TEXT NOT NULL DEFAULT 'free',
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS notes (
    id TEXT PRIMARY KEY NOT NULL,
    workspace_id TEXT NOT NULL REFERENCES workspaces(id) ON DELETE CASCADE,
    title TEXT NOT NULL DEFAULT 'Bez tytułu',
    body TEXT NOT NULL DEFAULT '',
    tags TEXT NOT NULL DEFAULT '[]',
    pinned INTEGER NOT NULL DEFAULT 0,
    folder TEXT NOT NULL DEFAULT 'Notatki',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS documents (
    id TEXT PRIMARY KEY NOT NULL,
    workspace_id TEXT NOT NULL REFERENCES workspaces(id) ON DELETE CASCADE,
    name TEXT NOT NULL,
    kind TEXT NOT NULL DEFAULT 'doc',
    folder TEXT NOT NULL DEFAULT 'Dokumenty',
    content TEXT NOT NULL DEFAULT '',
    size INTEGER NOT NULL DEFAULT 0,
    shared INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS contacts (
    id TEXT PRIMARY KEY NOT NULL,
    workspace_id TEXT NOT NULL REFERENCES workspaces(id) ON DELETE CASCADE,
    name TEXT NOT NULL,
    email TEXT NOT NULL DEFAULT '',
    phone TEXT NOT NULL DEFAULT '',
    organization TEXT NOT NULL DEFAULT '',
    role TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'warm',
    value REAL NOT NULL DEFAULT 0,
    source TEXT NOT NULL DEFAULT '',
    last_contact TEXT,
    notes TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS organizations (
    id TEXT PRIMARY KEY NOT NULL,
    workspace_id TEXT NOT NULL REFERENCES workspaces(id) ON DELETE CASCADE,
    name TEXT NOT NULL,
    category TEXT NOT NULL DEFAULT '',
    size TEXT NOT NULL DEFAULT '',
    website TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS pipeline_items (
    id TEXT PRIMARY KEY NOT NULL,
    workspace_id TEXT NOT NULL REFERENCES workspaces(id) ON DELETE CASCADE,
    title TEXT NOT NULL,
    value REAL NOT NULL DEFAULT 0,
    stage TEXT NOT NULL DEFAULT 'discovery',
    probability INTEGER NOT NULL DEFAULT 15,
    contact_id TEXT REFERENCES contacts(id) ON DELETE SET NULL,
    expected_close_date TEXT,
    notes TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS tasks (
    id TEXT PRIMARY KEY NOT NULL,
    workspace_id TEXT NOT NULL REFERENCES workspaces(id) ON DELETE CASCADE,
    title TEXT NOT NULL,
    description TEXT NOT NULL DEFAULT '',
    priority TEXT NOT NULL DEFAULT 'medium',
    status TEXT NOT NULL DEFAULT 'pending',
    tags TEXT NOT NULL DEFAULT '[]',
    due_date TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS transactions (
    id TEXT PRIMARY KEY NOT NULL,
    workspace_id TEXT NOT NULL REFERENCES workspaces(id) ON DELETE CASCADE,
    date TEXT NOT NULL,
    type TEXT NOT NULL DEFAULT 'expense',
    account TEXT NOT NULL DEFAULT 'Firmowe',
    category TEXT NOT NULL DEFAULT 'Inne',
    amount REAL NOT NULL DEFAULT 0,
    note TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS vault_entries (
    id TEXT PRIMARY KEY NOT NULL,
    workspace_id TEXT NOT NULL REFERENCES workspaces(id) ON DELETE CASCADE,
    service TEXT NOT NULL,
    login TEXT NOT NULL DEFAULT '',
    secret TEXT NOT NULL DEFAULT '',
    notes TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS inbox_messages (
    id TEXT PRIMARY KEY NOT NULL,
    workspace_id TEXT NOT NULL REFERENCES workspaces(id) ON DELETE CASCADE,
    subject TEXT NOT NULL,
    sender TEXT NOT NULL,
    preview TEXT NOT NULL DEFAULT '',
    body TEXT NOT NULL DEFAULT '',
    read INTEGER NOT NULL DEFAULT 0,
    starred INTEGER NOT NULL DEFAULT 0,
    received_at TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS activity_entries (
    id TEXT PRIMARY KEY NOT NULL,
    workspace_id TEXT NOT NULL REFERENCES workspaces(id) ON DELETE CASCADE,
    type TEXT NOT NULL DEFAULT 'note',
    title TEXT NOT NULL,
    detail TEXT NOT NULL DEFAULT '',
    actor TEXT NOT NULL DEFAULT 'Ty',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS chat_threads (
    id TEXT PRIMARY KEY NOT NULL,
    workspace_id TEXT NOT NULL REFERENCES workspaces(id) ON DELETE CASCADE,
    title TEXT NOT NULL DEFAULT 'Nowa rozmowa',
    model TEXT NOT NULL DEFAULT 'google/gemma-4-12b-it',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS chat_messages (
    id TEXT PRIMARY KEY NOT NULL,
    workspace_id TEXT NOT NULL REFERENCES workspaces(id) ON DELETE CASCADE,
    thread_id TEXT NOT NULL REFERENCES chat_threads(id) ON DELETE CASCADE,
    role TEXT NOT NULL DEFAULT 'user',
    content TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS snippets (
    id TEXT PRIMARY KEY NOT NULL,
    workspace_id TEXT NOT NULL REFERENCES workspaces(id) ON DELETE CASCADE,
    title TEXT NOT NULL,
    language TEXT NOT NULL,
    source TEXT NOT NULL,
    output TEXT NOT NULL DEFAULT '',
    failed INTEGER NOT NULL DEFAULT 0,
    duration_ms INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_notes_workspace ON notes(workspace_id);
CREATE INDEX IF NOT EXISTS idx_documents_workspace ON documents(workspace_id);
CREATE INDEX IF NOT EXISTS idx_contacts_workspace ON contacts(workspace_id);
CREATE INDEX IF NOT EXISTS idx_organizations_workspace ON organizations(workspace_id);
CREATE INDEX IF NOT EXISTS idx_pipeline_workspace ON pipeline_items(workspace_id);
CREATE INDEX IF NOT EXISTS idx_tasks_workspace ON tasks(workspace_id);
CREATE INDEX IF NOT EXISTS idx_transactions_workspace ON transactions(workspace_id);
CREATE INDEX IF NOT EXISTS idx_vault_workspace ON vault_entries(workspace_id);
CREATE INDEX IF NOT EXISTS idx_inbox_workspace ON inbox_messages(workspace_id);
CREATE INDEX IF NOT EXISTS idx_activity_workspace ON activity_entries(workspace_id);
CREATE INDEX IF NOT EXISTS idx_threads_workspace ON chat_threads(workspace_id);
CREATE INDEX IF NOT EXISTS idx_messages_thread ON chat_messages(thread_id);
CREATE INDEX IF NOT EXISTS idx_snippets_workspace ON snippets(workspace_id);
"#;
