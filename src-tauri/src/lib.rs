use std::process::{Child, Command, Stdio};
use std::sync::Mutex;

use tauri::Manager;

struct ApiProcess(Mutex<Option<Child>>);

const API_BINARY: &str = if cfg!(windows) {
    "docsly-api.exe"
} else {
    "docsly-api"
};

fn api_candidates() -> Vec<std::path::PathBuf> {
    let mut candidates = Vec::new();
    if let Some(directory) = std::env::current_exe()
        .ok()
        .and_then(|path| path.parent().map(|dir| dir.to_path_buf()))
    {
        candidates.push(directory.join(API_BINARY));
        candidates.push(directory.join("resources").join(API_BINARY));
        candidates.push(directory.join("..").join("Resources").join(API_BINARY));
    }
    if let Ok(path) = std::env::var("DOCSLY_API_BINARY") {
        candidates.insert(0, std::path::PathBuf::from(path));
    }
    candidates
}

fn spawn_api() -> Option<Child> {
    let executable = api_candidates().into_iter().find(|path| path.exists())?;
    Command::new(executable)
        .stdout(Stdio::null())
        .stderr(Stdio::null())
        .spawn()
        .ok()
}

#[cfg_attr(mobile, tauri::mobile_entry_point)]
pub fn run() {
    tauri::Builder::default()
        .manage(ApiProcess(Mutex::new(None)))
        .setup(|app| {
            if let Some(child) = spawn_api() {
                let state = app.state::<ApiProcess>();
                *state.0.lock().expect("api state") = Some(child);
            }
            Ok(())
        })
        .on_window_event(|window, event| {
            if let tauri::WindowEvent::Destroyed = event {
                let state = window.state::<ApiProcess>();
                let child = state.0.lock().expect("api state").take();
                if let Some(mut child) = child {
                    let _ = child.kill();
                }
            }
        })
        .run(tauri::generate_context!())
        .expect("nie udało się uruchomić Docsly");
}
