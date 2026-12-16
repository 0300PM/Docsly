use docsly_api::{config::Config, serve};

#[tokio::main]
async fn main() {
    tracing_subscriber::fmt()
        .with_env_filter(
            tracing_subscriber::EnvFilter::try_from_default_env()
                .unwrap_or_else(|_| "info,sqlx=warn".into()),
        )
        .init();

    if let Err(error) = serve(Config::from_env()).await {
        eprintln!("Nie udało się uruchomić Docsly API: {error}");
        std::process::exit(1);
    }
}
