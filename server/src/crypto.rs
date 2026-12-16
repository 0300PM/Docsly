use base64::{engine::general_purpose::STANDARD, Engine};
use chacha20poly1305::aead::{Aead, KeyInit};
use chacha20poly1305::{ChaCha20Poly1305, Key, Nonce};
use sha2::{Digest, Sha256};

use crate::config::Config;

const NONCE_LEN: usize = 12;

fn cipher(config: &Config) -> ChaCha20Poly1305 {
    let digest = Sha256::digest(config.vault_key().as_bytes());
    let key = Key::from_slice(&digest);
    ChaCha20Poly1305::new(key)
}

pub fn encrypt(config: &Config, plain: &str) -> String {
    let nonce_bytes = uuid::Uuid::new_v4();
    let nonce = Nonce::from_slice(&nonce_bytes.as_bytes()[..NONCE_LEN]);
    let sealed = cipher(config).encrypt(nonce, plain.as_bytes());
    match sealed {
        Ok(bytes) => {
            let mut payload = nonce.to_vec();
            payload.extend_from_slice(&bytes);
            format!("v1:{}", STANDARD.encode(payload))
        }
        Err(_) => String::new(),
    }
}

pub fn decrypt(config: &Config, stored: &str) -> String {
    let Some(encoded) = stored.strip_prefix("v1:") else {
        return stored.to_string();
    };
    let Ok(bytes) = STANDARD.decode(encoded) else {
        return String::new();
    };
    if bytes.len() <= NONCE_LEN {
        return String::new();
    }
    let (nonce, body) = bytes.split_at(NONCE_LEN);
    cipher(config)
        .decrypt(Nonce::from_slice(nonce), body)
        .map(|plain| String::from_utf8_lossy(&plain).to_string())
        .unwrap_or_default()
}

pub fn hash_password(password: &str) -> String {
    bcrypt::hash(password, bcrypt::DEFAULT_COST).unwrap_or_default()
}

pub fn verify_password(password: &str, hash: &str) -> bool {
    bcrypt::verify(password, hash).unwrap_or(false)
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::path::PathBuf;

    fn config() -> Config {
        Config {
            port: 0,
            database_path: PathBuf::from(":memory:"),
            secret_key: "test-secret-key-with-enough-bytes".into(),
            vault_secret: String::new(),
            bootstrap_email: "dev@docsly.local".into(),
            bootstrap_password: "docsly-dev".into(),
            assistant_provider: "custom".into(),
            assistant_provider_url: String::new(),
            assistant_api_key: String::new(),
            assistant_model: String::new(),
            piston_url: "http://localhost:2000".into(),
            sandbox_enabled: false,
            allowed_origins: Vec::new(),
            access_token_ttl_minutes: 60,
            static_dir: None,
        }
    }

    #[test]
    fn secret_round_trip() {
        let config = config();
        let encrypted = encrypt(&config, "tajne-haslo");
        assert!(encrypted.starts_with("v1:"));
        assert_ne!(encrypted, "tajne-haslo");
        assert_eq!(decrypt(&config, &encrypted), "tajne-haslo");
    }

    #[test]
    fn password_hash_verifies() {
        let hash = hash_password("docsly-dev");
        assert!(verify_password("docsly-dev", &hash));
        assert!(!verify_password("inne", &hash));
    }
}
