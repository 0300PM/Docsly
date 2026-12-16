use chrono::{DateTime, SecondsFormat, Utc};

pub fn now_iso() -> String {
    Utc::now().to_rfc3339_opts(SecondsFormat::Micros, true)
}

pub fn now_epoch() -> i64 {
    Utc::now().timestamp()
}

pub fn normalise(value: &str) -> String {
    match DateTime::parse_from_rfc3339(value) {
        Ok(moment) => moment
            .with_timezone(&Utc)
            .to_rfc3339_opts(SecondsFormat::Micros, true),
        Err(_) => value.to_string(),
    }
}

pub fn normalise_optional(value: Option<String>) -> Option<String> {
    value.as_deref().map(normalise)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn keeps_utc_moments_and_passes_dates() {
        assert_eq!(
            normalise("2026-01-01T10:00:00Z"),
            "2026-01-01T10:00:00.000000Z"
        );
        assert_eq!(normalise("2026-01-05"), "2026-01-05");
    }
}
