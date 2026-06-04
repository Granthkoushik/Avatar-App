#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]

use std::process::{Command, Stdio};
use std::os::windows::process::CommandExt;

use std::path::Path;

fn main() {
    const CREATE_NO_WINDOW: u32 = 0x08000000;

    // 1. Try to find server.exe in the same folder as current executable
    let mut server_path = std::env::current_exe().unwrap();
    server_path.pop();
    server_path.push("server.exe");

    // 2. Determine path to run (adjacent server.exe or local dev fallback)
    let (path_to_run, server_dir) = if server_path.exists() {
        let mut dir = server_path.clone();
        dir.pop();
        (server_path, dir)
    } else {
        (
            Path::new("C:\\AVATAR_APP\\config\\Avatar App\\dist\\server.exe").to_path_buf(),
            Path::new("C:\\AVATAR_APP\\config\\Avatar App\\dist").to_path_buf(),
        )
    };

    if path_to_run.exists() {
        let _ = Command::new(&path_to_run)
            .current_dir(&server_dir)
            .creation_flags(CREATE_NO_WINDOW)
            .stdin(Stdio::null())
            .stdout(Stdio::null())
            .stderr(Stdio::null())
            .spawn();
    } else {
        // Fallback to python server.py for dev mode
        let _ = Command::new("python")
            .arg("C:\\AVATAR_APP\\config\\Avatar App\\server.py")
            .current_dir("C:\\AVATAR_APP")
            .creation_flags(CREATE_NO_WINDOW)
            .stdin(Stdio::null())
            .stdout(Stdio::null())
            .stderr(Stdio::null())
            .spawn();
    }

    // Launch Tauri app
    let app = tauri::Builder::default()
        .plugin(tauri_plugin_opener::init())
        .build(tauri::generate_context!())
        .expect("error while building tauri application");

    app.run(|_app_handle, event| match event {
        tauri::RunEvent::ExitRequested { .. } => {
            // Send shutdown signal to the flask server
            use std::io::Write;
            use std::net::TcpStream;
            use std::time::Duration;
            if let Ok(mut stream) = TcpStream::connect_timeout(
                &"127.0.0.1:5000".parse::<std::net::SocketAddr>().unwrap(),
                Duration::from_millis(1000),
            ) {
                let _ = stream.set_write_timeout(Some(Duration::from_millis(1000)));
                let request = "GET /shutdown HTTP/1.1\r\nHost: 127.0.0.1:5000\r\nConnection: close\r\n\r\n";
                let _ = stream.write_all(request.as_bytes());
                let _ = stream.flush();
            }
        }
        _ => {}
    });
}
