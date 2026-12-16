use futures_util::Stream;

use crate::config::{Config, DEFAULT_PISTON_URL, SYSTEM_PROMPT};

pub const PROVIDER_IDS: [&str; 4] = ["gemma", "gemini", "openai", "custom"];

#[derive(Clone, Debug)]
pub struct Provider {
    id: String,
    model: String,
    url: String,
    pub api_key: String,
    configured: bool,
}

fn default_model(id: &str) -> &'static str {
    match id {
        "gemini" => "gemini-2.5-flash",
        "openai" => "gpt-4o-mini",
        _ => "google/gemma-4-12b-it",
    }
}

fn default_url(id: &str) -> &'static str {
    match id {
        "gemma" => "http://127.0.0.1:9379/v1/chat/completions",
        "gemini" => "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions",
        "openai" => "https://api.openai.com/v1/chat/completions",
        _ => "",
    }
}

pub fn is_local(url: &str) -> bool {
    ["127.0.0.1", "localhost", "::1", "0.0.0.0", "[::1]"]
        .iter()
        .any(|host| url.contains(host))
}

impl Provider {
    pub fn new(id: &str, url: &str, api_key: &str, model: &str) -> Self {
        let id = if PROVIDER_IDS.contains(&id) {
            id
        } else {
            "custom"
        };
        let resolved_url = if url.is_empty() {
            default_url(id).to_string()
        } else {
            url.to_string()
        };
        let resolved_model = if model.is_empty() {
            default_model(id).to_string()
        } else {
            model.to_string()
        };
        let configured =
            !resolved_url.is_empty() && (is_local(&resolved_url) || !api_key.is_empty());
        Self {
            id: id.to_string(),
            model: resolved_model,
            url: resolved_url,
            api_key: api_key.to_string(),
            configured,
        }
    }

    pub fn id(&self) -> &str {
        &self.id
    }

    pub fn model(&self) -> &str {
        &self.model
    }

    pub fn url(&self) -> &str {
        &self.url
    }

    pub fn configured(&self) -> bool {
        self.configured
    }
}

pub fn resolve(config: &Config) -> Provider {
    Provider::new(
        &config.assistant_provider,
        &config.assistant_provider_url,
        &config.assistant_api_key,
        &config.assistant_model,
    )
}

pub fn build(id: &str, url: &str, api_key: &str, model: &str) -> Provider {
    Provider::new(id, url, api_key, model)
}

pub fn messages(history: &[(String, String)]) -> Vec<serde_json::Value> {
    let mut payload = vec![serde_json::json!({ "role": "system", "content": SYSTEM_PROMPT })];
    for (role, content) in history
        .iter()
        .rev()
        .take(20)
        .collect::<Vec<_>>()
        .into_iter()
        .rev()
    {
        let role = if role == "assistant" {
            "assistant"
        } else {
            "user"
        };
        payload.push(serde_json::json!({ "role": role, "content": content }));
    }
    payload
}

pub type ChunkStream = std::pin::Pin<Box<dyn Stream<Item = String> + Send>>;

pub fn answer(provider: &Provider, history: &[(String, String)]) -> ChunkStream {
    let provider = provider.clone();
    let history = history.to_vec();
    Box::pin(async_stream::stream! {
        if !provider.configured() {
            let last = history
                .iter()
                .rev()
                .find(|(role, _)| role == "user")
                .map(|(_, content)| content.clone())
                .unwrap_or_default();
            yield format!("{}{}", crate::config::DEMO_PREFIX, last);
            return;
        }
        match crate::llm::stream(&provider, &history).await {
            Ok(mut chunks) => {
                while let Some(chunk) = futures_util::StreamExt::next(&mut chunks).await {
                    yield chunk;
                }
            }
            Err(error) => {
                tracing::warn!("assistant stream failed: {error}");
                yield "Asystent jest chwilowo niedostępny. Sprawdź, czy serwer modelu działa.".to_string();
            }
        }
    })
}

pub fn piston_url(config: &Config) -> &str {
    if config.piston_url.is_empty() {
        DEFAULT_PISTON_URL
    } else {
        &config.piston_url
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn gemma_is_local_by_default() {
        let provider = build("gemma", "", "", "");
        assert_eq!(provider.model(), "google/gemma-4-12b-it");
        assert!(provider.configured());
        assert!(is_local(provider.url()));
    }

    #[test]
    fn cloud_provider_needs_a_key() {
        assert!(!build("gemini", "", "", "").configured());
        assert!(build("gemini", "", "key", "").configured());
    }

    #[test]
    fn unknown_provider_falls_back_to_custom() {
        let provider = build("nieznany", "", "", "");
        assert_eq!(provider.id(), "custom");
        assert!(!provider.configured());
    }
}
