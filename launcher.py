import os
import sys
import subprocess

def main():
    # 1. Determine temporary extraction path (sys._MEIPASS)
    if getattr(sys, 'frozen', False):
        base_path = sys._MEIPASS
    else:
        base_path = os.path.dirname(os.path.abspath(__file__))
    
    # 2. Paths to wrapped executables
    tauri_app_path = os.path.join(base_path, "avatar-app.exe")
    
    # 3. Setup persistent data directory in %APPDATA%\AvatarApp
    appdata = os.environ.get("APPDATA")
    if appdata:
        persistent_dir = os.path.join(appdata, "AvatarApp")
    else:
        # Fallback to local data folder next to launcher
        launcher_exe_dir = os.path.dirname(sys.executable) if getattr(sys, 'frozen', False) else base_path
        persistent_dir = os.path.join(launcher_exe_dir, "data")
        
    os.makedirs(persistent_dir, exist_ok=True)
    
    # Ensure standard "data" subdirectory exists in APPDATA
    # memory.py/indexer.py use os.path.join(BASE_DIR, "data", "...")
    os.makedirs(os.path.join(persistent_dir, "data"), exist_ok=True)
    
    # 4. Set the environment variable for the backend server
    os.environ["AVATAR_DATA_DIR"] = persistent_dir
    
    # 5. Spawn avatar-app.exe
    try:
        # We start avatar-app.exe and wait for it to finish.
        # Startupinfo hides the window, ensuring no console flash.
        startupinfo = subprocess.STARTUPINFO()
        startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW
        startupinfo.wShowWindow = subprocess.SW_HIDE
        
        # Start avatar-app.exe and block until it exits
        p = subprocess.run([tauri_app_path], startupinfo=startupinfo)
        sys.exit(p.returncode)
    except Exception as e:
        # If anything fails, write a simple error log next to the launcher
        launcher_exe_dir = os.path.dirname(sys.executable) if getattr(sys, 'frozen', False) else base_path
        launcher_log = os.path.join(launcher_exe_dir, "launcher_error.txt")
        with open(launcher_log, "w", encoding="utf-8") as f:
            f.write(f"Error launching avatar-app: {str(e)}\n")
        sys.exit(1)

if __name__ == "__main__":
    main()
