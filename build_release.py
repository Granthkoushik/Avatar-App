import os
import sys
import shutil
import subprocess

def run_cmd(cmd, cwd=None):
    print(f"\n--- Running: {cmd} (in {cwd or 'current directory'}) ---")
    res = subprocess.run(cmd, shell=True, cwd=cwd)
    if res.returncode != 0:
        print(f"ERROR: Command '{cmd}' failed with exit code {res.returncode}")
        sys.exit(res.returncode)

def main():
    root_dir = r"C:\AVATAR_APP"
    config_dir = os.path.join(root_dir, "config", "Avatar App")
    
    # 1. Build Python Backend (server.exe)
    print("\n=== [1/5] Building Python Backend (PyInstaller) ===")
    run_cmd("python -m PyInstaller --clean server.spec", cwd=config_dir)
    
    server_exe = os.path.join(config_dir, "dist", "server.exe")
    if not os.path.exists(server_exe):
        print(f"ERROR: server.exe was not created at {server_exe}")
        sys.exit(1)
    print("Python Backend built successfully.")
    
    # 2. Build Tauri Frontend (avatar-app.exe)
    print("\n=== [2/5] Building Tauri Desktop Frontend ===")
    run_cmd("npm run tauri build", cwd=config_dir)
    
    # Locate built avatar-app.exe
    release_dir = os.path.join(config_dir, "src-tauri", "target", "release")
    tauri_exe = None
    if os.path.exists(os.path.join(release_dir, "avatar-app.exe")):
        tauri_exe = os.path.join(release_dir, "avatar-app.exe")
    else:
        # Search recursively in case it's in a subdirectory (like bundle/msi)
        for root, dirs, files in os.walk(release_dir):
            if "avatar-app.exe" in files:
                tauri_exe = os.path.join(root, "avatar-app.exe")
                break
                
    if not tauri_exe:
        print("ERROR: avatar-app.exe not found under target/release")
        sys.exit(1)
    print(f"Tauri Desktop App built successfully at: {tauri_exe}")
    
    # 3. Create a clean staging directory for single-exe packaging
    print("\n=== [3/5] Creating Staging Environment ===")
    staging_dir = os.path.join(root_dir, "build_staging")
    if os.path.exists(staging_dir):
        shutil.rmtree(staging_dir)
    os.makedirs(staging_dir)
    
    # Copy main executables
    print("Copying executables to staging...")
    shutil.copy2(tauri_exe, os.path.join(staging_dir, "avatar-app.exe"))
    shutil.copy2(server_exe, os.path.join(staging_dir, "server.exe"))
    
    # Copy speech recognition model folder
    model_src = os.path.join(root_dir, "model")
    model_dst = os.path.join(staging_dir, "model")
    print(f"Copying model folder from {model_src} to {model_dst}...")
    shutil.copytree(model_src, model_dst)
    
    # Copy initial database folder
    data_src = os.path.join(root_dir, "data")
    data_dst = os.path.join(staging_dir, "data")
    print(f"Copying initial data database files from {data_src} to {data_dst}...")
    shutil.copytree(data_src, data_dst)
    
    # 4. Compile the launcher and bundle all staged files
    print("\n=== [4/5] Building Standalone Launcher & Bundling All Files ===")
    
    # Locate icon if it exists
    icon_path = os.path.join(config_dir, "src-tauri", "icons", "icon.ico")
    icon_option = f"'{icon_path}'" if os.path.exists(icon_path) else "None"
    
    # We write a custom launcher spec file to root_dir
    launcher_spec = f"""# -*- mode: python ; coding: utf-8 -*-

a = Analysis(
    ['launcher.py'],
    pathex=['{root_dir}'],
    binaries=[],
    datas=[
        ('{staging_dir.replace(os.sep, "/")}/avatar-app.exe', '.'),
        ('{staging_dir.replace(os.sep, "/")}/server.exe', '.'),
        ('{staging_dir.replace(os.sep, "/")}/model', 'model'),
        ('{staging_dir.replace(os.sep, "/")}/data', 'data')
    ],
    hiddenimports=[],
    hookspath=[],
    hooksconfig={{}},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name='Avatar',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon={icon_option}
)
"""
    
    launcher_spec_path = os.path.join(root_dir, "launcher.spec")
    with open(launcher_spec_path, "w", encoding="utf-8") as f:
        f.write(launcher_spec)
        
    # Run PyInstaller to build the single Avatar.exe
    run_cmd("python -m PyInstaller --clean launcher.spec", cwd=root_dir)
    
    # Copy final executable to root folder
    final_exe = os.path.join(root_dir, "dist", "Avatar.exe")
    if os.path.exists(final_exe):
        shutil.copy2(final_exe, os.path.join(root_dir, "Avatar.exe"))
        print("\n=======================================================")
        print("SUCCESS! Standalone portable executable created:")
        print("C:\\AVATAR_APP\\Avatar.exe")
        print("=======================================================")
    else:
        print("ERROR: Avatar.exe was not created in dist folder.")
        sys.exit(1)
        
    # 5. Clean up temporary staging/build directories
    print("\n=== [5/5] Cleaning up temporary build artifacts ===")
    try:
        shutil.rmtree(staging_dir)
        os.remove(launcher_spec_path)
        # Note: We can keep the build/dist directories, or remove launcher spec.
        # Keeping dist/build of PyInstaller is normal, but the root Avatar.exe is the final output.
    except Exception as e:
        print(f"Warning: Cleanup failed: {e}")

if __name__ == "__main__":
    main()
