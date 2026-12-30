use std::net::TcpStream;
use std::os::windows::process::CommandExt;
use std::path::PathBuf;
use std::process::Command;

const CREATE_NO_WINDOW: u32 = 0x08000000;

fn workspace_root() -> Option<PathBuf> {
    let exe = std::env::current_exe().ok()?;
    let mut cur = exe.as_path();
    for _ in 0..6 {
        cur = cur.parent()?;
    }
    Some(cur.to_path_buf())
}

fn ensure_python_backend() {
    if TcpStream::connect("127.0.0.1:8765").is_ok() {
        return;
    }
    if let Some(root) = workspace_root() {
        let py = root.join(".venv").join("Scripts").join("python.exe");
        if py.is_file() {
            let _ = Command::new(py)
                .args(["-m", "may_ai.server"])
                .current_dir(root)
                .creation_flags(CREATE_NO_WINDOW)
                .spawn();
        }
    }
}

#[tauri::command]
fn system_greeting() -> String {
    "MAY HUD ONLINE".to_string()
}

#[cfg_attr(mobile, tauri::mobile_entry_point)]
pub fn run() {
    ensure_python_backend();
    tauri::Builder::default()
        .invoke_handler(tauri::generate_handler![system_greeting])
        .run(tauri::generate_context!())
        .expect("error while running May AI desktop shell");
}
