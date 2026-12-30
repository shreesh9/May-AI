#[tauri::command]
fn system_greeting() -> String {
    "MAY HUD ONLINE".to_string()
}

#[cfg_attr(mobile, tauri::mobile_entry_point)]
pub fn run() {
    tauri::Builder::default()
        .invoke_handler(tauri::generate_handler![system_greeting])
        .run(tauri::generate_context!())
        .expect("error while running May AI desktop shell");
}
