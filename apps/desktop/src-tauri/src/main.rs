#![windows_subsystem = "windows"]

fn main() {
    // Keep WebView2 user data strictly inside the local workspace toolchain folder
    if std::env::var_os("WEBVIEW2_USER_DATA_FOLDER").is_none() {
        if let Ok(exe) = std::env::current_exe() {
            // .../apps/desktop/src-tauri/target/<triple>/debug/may-ai-desktop.exe -> walk up 6 levels
            let mut root = exe.as_path();
            for _ in 0..6 {
                if let Some(p) = root.parent() {
                    root = p;
                }
            }
            let wv_dir = root.join(".toolchain").join("webview2");
            let _ = std::fs::create_dir_all(&wv_dir);
            if wv_dir.exists() {
                std::env::set_var("WEBVIEW2_USER_DATA_FOLDER", wv_dir);
            }
        }
    }
    may_ai_desktop_lib::run();
}
