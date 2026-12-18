use std::collections::BTreeMap;

use serde_json::{Map, Value};

use crate::error::{ApiError, ApiResult};
use crate::state::AppState;
use crate::time;

#[derive(Clone, Copy)]
pub enum Kind {
    Text,
    Bool,
    Money,
    Integer,
    Tags,
}

#[derive(Clone, Copy)]
pub struct Field {
    pub name: &'static str,
    pub column: &'static str,
    pub kind: Kind,
    pub required: bool,
    pub max: usize,
}

#[derive(Clone, Copy)]
pub struct Spec {
    pub table: &'static str,
    pub fields: &'static [Field],
    pub order: &'static str,
    pub descending: bool,
    pub limit: Option<u32>,
    pub secret: Option<&'static str>,
    pub has_stamps: bool,
}

const fn field(
    name: &'static str,
    column: &'static str,
    kind: Kind,
    required: bool,
    max: usize,
) -> Field {
    Field {
        name,
        column,
        kind,
        required,
        max,
    }
}

const fn text(name: &'static str, column: &'static str, required: bool, max: usize) -> Field {
    field(name, column, Kind::Text, required, max)
}

const fn optional_text(name: &'static str, column: &'static str, max: usize) -> Field {
    field(name, column, Kind::Text, false, max)
}

const fn boolean(name: &'static str, column: &'static str) -> Field {
    field(name, column, Kind::Bool, false, 0)
}

const fn money(name: &'static str, column: &'static str) -> Field {
    field(name, column, Kind::Money, false, 0)
}

const fn tags(name: &'static str, column: &'static str) -> Field {
    field(name, column, Kind::Tags, false, 0)
}

const NOTE_FIELDS: &[Field] = &[
    text("title", "title", false, 200),
    optional_text("body", "body", usize::MAX),
    tags("tags", "tags"),
    boolean("pinned", "pinned"),
    text("folder", "folder", false, 80),
];

const DOCUMENT_FIELDS: &[Field] = &[
    text("name", "name", true, 200),
    text("kind", "kind", false, 16),
    text("folder", "folder", false, 80),
    optional_text("content", "content", usize::MAX),
    field("size", "size", Kind::Money, false, 0),
    boolean("shared", "shared"),
];

const CONTACT_FIELDS: &[Field] = &[
    text("name", "name", true, 160),
    text("email", "email", false, 254),
    text("phone", "phone", false, 40),
    text("organization", "organization", false, 160),
    text("role", "role", false, 120),
    text("status", "status", false, 8),
    money("value", "value"),
    text("source", "source", false, 80),
    optional_text("lastContact", "last_contact", 64),
    optional_text("notes", "notes", usize::MAX),
];

const ORGANIZATION_FIELDS: &[Field] = &[
    text("name", "name", true, 160),
    text("category", "category", false, 80),
    text("size", "size", false, 40),
    text("website", "website", false, 200),
];

const PIPELINE_FIELDS: &[Field] = &[
    text("title", "title", true, 200),
    money("value", "value"),
    text("stage", "stage", false, 16),
    field("probability", "probability", Kind::Integer, false, 0),
    optional_text("contactId", "contact_id", 64),
    optional_text("expectedCloseDate", "expected_close_date", 64),
    optional_text("notes", "notes", usize::MAX),
];

const TASK_FIELDS: &[Field] = &[
    text("title", "title", true, 200),
    optional_text("description", "description", usize::MAX),
    text("priority", "priority", false, 8),
    text("status", "status", false, 16),
    tags("tags", "tags"),
    optional_text("dueDate", "due_date", 64),
];

const TRANSACTION_FIELDS: &[Field] = &[
    text("date", "date", true, 32),
    text("type", "type", false, 8),
    text("account", "account", false, 80),
    text("category", "category", false, 80),
    money("amount", "amount"),
    optional_text("note", "note", usize::MAX),
];

const VAULT_FIELDS: &[Field] = &[
    text("service", "service", true, 160),
    text("login", "login", false, 200),
    optional_text("secret", "secret", usize::MAX),
    optional_text("notes", "notes", usize::MAX),
];

const INBOX_FIELDS: &[Field] = &[
    text("subject", "subject", true, 240),
    text("sender", "sender", true, 160),
    optional_text("preview", "preview", usize::MAX),
    optional_text("body", "body", usize::MAX),
    boolean("read", "read"),
    boolean("starred", "starred"),
    optional_text("receivedAt", "received_at", 64),
];

const ACTIVITY_FIELDS: &[Field] = &[
    text("type", "type", false, 16),
    text("title", "title", true, 240),
    optional_text("detail", "detail", usize::MAX),
    text("actor", "actor", false, 120),
];

const THREAD_FIELDS: &[Field] = &[
    text("title", "title", false, 200),
    text("model", "model", false, 80),
];

const MESSAGE_FIELDS: &[Field] = &[
    text("threadId", "thread_id", true, 64),
    text("role", "role", false, 16),
    optional_text("content", "content", usize::MAX),
];

const SNIPPET_FIELDS: &[Field] = &[
    text("title", "title", true, 160),
    text("language", "language", true, 32),
    optional_text("source", "source", usize::MAX),
    optional_text("output", "output", usize::MAX),
    boolean("failed", "failed"),
    field("durationMs", "duration_ms", Kind::Money, false, 0),
];

const NOTES: Spec = Spec {
    table: "notes",
    fields: NOTE_FIELDS,
    order: "updated_at",
    descending: true,
    limit: None,
    secret: None,
    has_stamps: true,
};

const DOCUMENTS: Spec = Spec {
    table: "documents",
    fields: DOCUMENT_FIELDS,
    order: "updated_at",
    descending: true,
    limit: None,
    secret: None,
    has_stamps: true,
};

const CONTACTS: Spec = Spec {
    table: "contacts",
    fields: CONTACT_FIELDS,
    order: "updated_at",
    descending: true,
    limit: None,
    secret: None,
    has_stamps: true,
};

const ORGANIZATIONS: Spec = Spec {
    table: "organizations",
    fields: ORGANIZATION_FIELDS,
    order: "updated_at",
    descending: true,
    limit: None,
    secret: None,
    has_stamps: true,
};

const PIPELINE: Spec = Spec {
    table: "pipeline_items",
    fields: PIPELINE_FIELDS,
    order: "updated_at",
    descending: true,
    limit: None,
    secret: None,
    has_stamps: true,
};

const TASKS: Spec = Spec {
    table: "tasks",
    fields: TASK_FIELDS,
    order: "updated_at",
    descending: true,
    limit: None,
    secret: None,
    has_stamps: true,
};

const TRANSACTIONS: Spec = Spec {
    table: "transactions",
    fields: TRANSACTION_FIELDS,
    order: "date",
    descending: true,
    limit: None,
    secret: None,
    has_stamps: true,
};

const VAULT: Spec = Spec {
    table: "vault_entries",
    fields: VAULT_FIELDS,
    order: "updated_at",
    descending: true,
    limit: None,
    secret: Some("secret"),
    has_stamps: true,
};

const INBOX: Spec = Spec {
    table: "inbox_messages",
    fields: INBOX_FIELDS,
    order: "updated_at",
    descending: true,
    limit: None,
    secret: None,
    has_stamps: true,
};

const ACTIVITY: Spec = Spec {
    table: "activity_entries",
    fields: ACTIVITY_FIELDS,
    order: "updated_at",
    descending: true,
    limit: Some(200),
    secret: None,
    has_stamps: true,
};

const THREADS: Spec = Spec {
    table: "chat_threads",
    fields: THREAD_FIELDS,
    order: "updated_at",
    descending: true,
    limit: None,
    secret: None,
    has_stamps: true,
};

const MESSAGES: Spec = Spec {
    table: "chat_messages",
    fields: MESSAGE_FIELDS,
    order: "created_at",
    descending: false,
    limit: None,
    secret: None,
    has_stamps: false,
};

const SNIPPETS: Spec = Spec {
    table: "snippets",
    fields: SNIPPET_FIELDS,
    order: "updated_at",
    descending: true,
    limit: Some(50),
    secret: None,
    has_stamps: true,
};

pub fn spec(name: &str) -> Option<Spec> {
    match name {
        "notes" => Some(NOTES),
        "documents" => Some(DOCUMENTS),
        "contacts" => Some(CONTACTS),
        "organizations" => Some(ORGANIZATIONS),
        "pipeline" => Some(PIPELINE),
        "tasks" => Some(TASKS),
        "transactions" => Some(TRANSACTIONS),
        "vault" => Some(VAULT),
        "inbox" => Some(INBOX),
        "activity" => Some(ACTIVITY),
        "threads" => Some(THREADS),
        "messages" => Some(MESSAGES),
        "snippets" => Some(SNIPPETS),
        _ => None,
    }
}

pub const ROUTES: [(&str, Spec); 13] = [
    ("notes", NOTES),
    ("documents", DOCUMENTS),
    ("contacts", CONTACTS),
    ("organizations", ORGANIZATIONS),
    ("pipeline", PIPELINE),
    ("tasks", TASKS),
    ("transactions", TRANSACTIONS),
    ("vault", VAULT),
    ("inbox", INBOX),
    ("activity", ACTIVITY),
    ("threads", THREADS),
    ("messages", MESSAGES),
    ("snippets", SNIPPETS),
];

pub type Row = BTreeMap<String, Value>;

pub fn decode_row(spec: &Spec, raw: &sqlx::sqlite::SqliteRow) -> ApiResult<Row> {
    use sqlx::{Row as SqlRow, ValueRef};
    let mut row = Row::new();
    row.insert("id".into(), Value::String(text_at(raw, "id")));
    if spec.has_stamps {
        row.insert(
            "createdAt".into(),
            Value::String(text_at(raw, "created_at")),
        );
        row.insert(
            "updatedAt".into(),
            Value::String(text_at(raw, "updated_at")),
        );
    }
    for field in spec.fields {
        let value = if raw
            .try_get_raw(field.column)
            .map(|v| v.is_null())
            .unwrap_or(true)
        {
            Value::Null
        } else {
            match field.kind {
                Kind::Text => Value::String(text_at(raw, field.column)),
                Kind::Bool => Value::Bool(raw.try_get::<i64, _>(field.column).unwrap_or(0) != 0),
                Kind::Money => {
                    let number = raw.try_get::<f64, _>(field.column).unwrap_or(0.0);
                    Value::from(number)
                }
                Kind::Integer => Value::from(raw.try_get::<i64, _>(field.column).unwrap_or(0)),
                Kind::Tags => {
                    let text = text_at(raw, field.column);
                    serde_json::from_str(&text).unwrap_or_else(|_| Value::Array(Vec::new()))
                }
            }
        };
        row.insert(field.name.to_string(), value);
    }
    Ok(row)
}

fn text_at(raw: &sqlx::sqlite::SqliteRow, column: &str) -> String {
    use sqlx::Row as SqlRow;
    raw.try_get::<String, _>(column).unwrap_or_default()
}

fn parse_text(field: &Field, value: &Value) -> ApiResult<String> {
    let text = match value {
        Value::String(text) => text.clone(),
        Value::Number(number) => number.to_string(),
        Value::Bool(flag) => flag.to_string(),
        Value::Null => String::new(),
        _ => {
            return Err(ApiError::invalid(format!(
                "Pole {} musi być tekstem.",
                field.name
            )))
        }
    };
    if field.required && text.trim().is_empty() {
        return Err(ApiError::invalid(format!(
            "Pole {} jest wymagane.",
            field.name
        )));
    }
    if field.max != usize::MAX && text.chars().count() > field.max {
        return Err(ApiError::invalid(format!(
            "Pole {} przekracza {} znaków.",
            field.name, field.max
        )));
    }
    Ok(text)
}

pub fn sanitise(
    spec: &Spec,
    config: &crate::config::Config,
    input: &Map<String, Value>,
) -> ApiResult<Vec<(String, Value)>> {
    let mut columns = Vec::new();
    for field in spec.fields {
        let Some(value) = input.get(field.name) else {
            continue;
        };
        let stored = match field.kind {
            Kind::Text => {
                let text = parse_text(field, value)?;
                if field.name.ends_with("At")
                    || field.name.ends_with("Date")
                    || field.name == "date"
                {
                    Value::String(time::normalise(&text))
                } else {
                    Value::String(text)
                }
            }
            Kind::Bool => Value::from(match value {
                Value::Bool(flag) => i64::from(*flag),
                Value::Number(number) => number.as_i64().unwrap_or(0),
                Value::String(text) => i64::from(text == "true"),
                _ => 0,
            }),
            Kind::Money => {
                let number = match value {
                    Value::Number(number) => number.as_f64().unwrap_or(0.0),
                    Value::String(text) => text.parse().unwrap_or(0.0),
                    Value::Bool(flag) => f64::from(u8::from(*flag)),
                    _ => 0.0,
                };
                Value::from(number)
            }
            Kind::Integer => {
                let number = match value {
                    Value::Number(number) => number.as_i64().unwrap_or(0),
                    Value::String(text) => text.parse::<i64>().unwrap_or(0),
                    Value::Bool(flag) => i64::from(*flag),
                    _ => 0,
                };
                Value::from(number)
            }
            Kind::Tags => {
                let list = match value {
                    Value::Array(items) => Value::Array(
                        items
                            .iter()
                            .map(|item| {
                                Value::String(item.as_str().unwrap_or_default().to_string())
                            })
                            .collect(),
                    ),
                    Value::String(text) => {
                        serde_json::from_str(text).unwrap_or_else(|_| Value::Array(Vec::new()))
                    }
                    _ => Value::Array(Vec::new()),
                };
                Value::String(list.to_string())
            }
        };
        columns.push((field.column.to_string(), stored));
    }
    if let Some(secret) = spec.secret {
        if let Some((_, Value::String(plain))) = columns.iter().find(|(column, _)| column == secret)
        {
            let encrypted = Value::String(crate::crypto::encrypt(config, plain.as_str()));
            if let Some(entry) = columns.iter_mut().find(|(column, _)| column == secret) {
                entry.1 = encrypted;
            }
        }
    }
    Ok(columns)
}

pub fn reveal(spec: &Spec, config: &crate::config::Config, row: &mut Row) {
    if let Some(secret) = spec.secret {
        let key = spec
            .fields
            .iter()
            .find(|field| field.column == secret)
            .map(|field| field.name)
            .unwrap_or(secret);
        if let Some(Value::String(stored)) = row.get(key) {
            row.insert(
                key.to_string(),
                Value::String(crate::crypto::decrypt(config, stored)),
            );
        }
    }
}

pub fn select_sql(spec: &Spec, by_id: bool) -> String {
    let mut sql = format!("SELECT * FROM {}", spec.table);
    let mut conditions = vec!["workspace_id = ?".to_string()];
    if by_id {
        conditions.push("id = ?".to_string());
    }
    sql.push_str(&format!(" WHERE {}", conditions.join(" AND ")));
    let direction = if spec.descending { "DESC" } else { "ASC" };
    sql.push_str(&format!(" ORDER BY {} {}", spec.order, direction));
    if let Some(limit) = spec.limit {
        sql.push_str(&format!(" LIMIT {limit}"));
    }
    sql
}

pub async fn list(state: &AppState, spec: &Spec, workspace_id: &str) -> ApiResult<Vec<Row>> {
    let rows = sqlx::query(&select_sql(spec, false))
        .bind(workspace_id)
        .fetch_all(&state.pool)
        .await?;
    rows.iter()
        .map(|raw| {
            let mut row = decode_row(spec, raw)?;
            reveal(spec, &state.config, &mut row);
            Ok(row)
        })
        .collect()
}

pub async fn fetch(state: &AppState, spec: &Spec, workspace_id: &str, id: &str) -> ApiResult<Row> {
    let rows = sqlx::query(&select_sql(spec, true))
        .bind(workspace_id)
        .bind(id)
        .fetch_all(&state.pool)
        .await?;
    let raw = rows
        .first()
        .ok_or_else(|| ApiError::not_found("Nie znaleziono zasobu."))?;
    let mut row = decode_row(spec, raw)?;
    reveal(spec, &state.config, &mut row);
    Ok(row)
}

pub async fn create(
    state: &AppState,
    spec: &Spec,
    workspace_id: &str,
    input: &Map<String, Value>,
) -> ApiResult<Row> {
    let id = input
        .get("id")
        .and_then(Value::as_str)
        .map(str::to_string)
        .unwrap_or_else(|| uuid::Uuid::new_v4().to_string());
    let columns = sanitise(spec, &state.config, input)?;
    let stamp = time::now_iso();
    let mut names = vec!["id".to_string(), "workspace_id".to_string()];
    names.extend(columns.iter().map(|(column, _)| column.clone()));
    names.push("created_at".into());
    names.push("updated_at".into());
    let placeholders = vec!["?"; names.len()].join(", ");
    let sql = format!(
        "INSERT INTO {} ({}) VALUES ({})",
        spec.table,
        names.join(", "),
        placeholders
    );
    let mut query = sqlx::query(&sql).bind(&id).bind(workspace_id);
    for (_, value) in &columns {
        query = bind(query, value);
    }
    query
        .bind(stamp.clone())
        .bind(stamp)
        .execute(&state.pool)
        .await?;
    fetch(state, spec, workspace_id, &id).await
}

pub async fn update(
    state: &AppState,
    spec: &Spec,
    workspace_id: &str,
    id: &str,
    input: &Map<String, Value>,
) -> ApiResult<Row> {
    fetch(state, spec, workspace_id, id).await?;
    let columns = sanitise(spec, &state.config, input)?;
    if !columns.is_empty() {
        let assignments = columns
            .iter()
            .map(|(column, _)| format!("{column} = ?"))
            .collect::<Vec<_>>()
            .join(", ");
        let sql = format!(
            "UPDATE {} SET {}, updated_at = ? WHERE id = ? AND workspace_id = ?",
            spec.table, assignments
        );
        let mut query = sqlx::query(&sql);
        for (_, value) in &columns {
            query = bind(query, value);
        }
        query
            .bind(time::now_iso())
            .bind(id)
            .bind(workspace_id)
            .execute(&state.pool)
            .await?;
    }
    fetch(state, spec, workspace_id, id).await
}

pub async fn remove(state: &AppState, spec: &Spec, workspace_id: &str, id: &str) -> ApiResult<()> {
    fetch(state, spec, workspace_id, id).await?;
    sqlx::query(&format!(
        "DELETE FROM {} WHERE id = ? AND workspace_id = ?",
        spec.table
    ))
    .bind(id)
    .bind(workspace_id)
    .execute(&state.pool)
    .await?;
    Ok(())
}

fn bind<'q>(
    query: sqlx::query::Query<'q, sqlx::Sqlite, sqlx::sqlite::SqliteArguments<'q>>,
    value: &'q Value,
) -> sqlx::query::Query<'q, sqlx::Sqlite, sqlx::sqlite::SqliteArguments<'q>> {
    match value {
        Value::String(text) => query.bind(text),
        Value::Number(number) => query.bind(number.as_f64().unwrap_or(0.0)),
        Value::Bool(flag) => query.bind(i64::from(*flag)),
        _ => query.bind(Option::<String>::None),
    }
}
