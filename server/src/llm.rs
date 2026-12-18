use std::pin::Pin;

use futures_util::{Stream, StreamExt};
use serde_json::{json, Value};

use crate::assistant::{messages, Provider};

pub type Chunks = Pin<Box<dyn Stream<Item = String> + Send>>;

pub async fn stream(provider: &Provider, history: &[(String, String)]) -> Result<Chunks, String> {
    let body = json!({
        "model": provider.model(),
        "messages": messages(history),
        "stream": true,
        "temperature": 0.3,
    });

    let mut request = reqwest::Client::new()
        .post(provider.url())
        .header("content-type", "application/json")
        .header("accept", "text/event-stream")
        .json(&body);
    if !provider.api_key.is_empty() {
        request = request.bearer_auth(provider.api_key.as_str());
    }

    tracing::info!(
        "assistant request to {} ({})",
        provider.url(),
        provider.model()
    );
    let response = request.send().await.map_err(|error| {
        tracing::warn!("assistant connection failed: {error}");
        error.to_string()
    })?;
    if !response.status().is_success() {
        let status = response.status();
        let detail = response.text().await.unwrap_or_default();
        return Err(format!("{status}: {detail}"));
    }

    let mut pending = String::new();
    let chunks = response.bytes_stream().filter_map(move |chunk| {
        let mut texts = Vec::new();
        match chunk {
            Ok(bytes) => {
                pending.push_str(&String::from_utf8_lossy(&bytes));
                while let Some(position) = pending.find('\n') {
                    let line = pending[..position].trim().to_string();
                    pending.drain(..=position);
                    if let Some(text) = extract(&line) {
                        texts.push(text);
                    }
                }
            }
            Err(error) => tracing::warn!("stream chunk failed: {error}"),
        }
        async move {
            if texts.is_empty() {
                None
            } else {
                Some(texts.concat())
            }
        }
    });

    Ok(Box::pin(chunks))
}

fn extract(line: &str) -> Option<String> {
    let payload = line.strip_prefix("data:")?.trim();
    if payload.is_empty() || payload == "[DONE]" {
        return None;
    }
    let value: Value = serde_json::from_str(payload).ok()?;
    value
        .get("choices")
        .and_then(Value::as_array)
        .and_then(|choices| choices.first())
        .and_then(|choice| {
            choice
                .get("delta")
                .and_then(|delta| delta.get("content"))
                .and_then(Value::as_str)
                .or_else(|| {
                    choice
                        .get("message")
                        .and_then(|message| message.get("content"))
                        .and_then(Value::as_str)
                })
        })
        .map(str::to_string)
}

#[cfg(test)]
mod tests {
    use super::extract;

    #[test]
    fn reads_openai_delta() {
        let line = r#"data: {"choices":[{"delta":{"content":"Cześć"}}]}"#;
        assert_eq!(extract(line).as_deref(), Some("Cześć"));
    }

    #[test]
    fn ignores_done_and_blank_lines() {
        assert!(extract("data: [DONE]").is_none());
        assert!(extract("").is_none());
    }
}
