"""import os
import json

INDEX_FILE = "data/index.json"


def build_index():
    index = {"apps": {}, "files": {}}

    # 🔥 Scan apps
    paths = [
        "C:\\Program Files",
        "C:\\Program Files (x86)"
    ]

    for base in paths:
        for root, dirs, files in os.walk(base):
            for file in files:
                if file.endswith(".exe"):
                    name = file.replace(".exe", "").lower()
                    index["apps"][name] = os.path.join(root, file)

    # 🔥 Scan user files (limit depth)
    user_path = os.path.expanduser("~")

    for root, dirs, files in os.walk(user_path):
        for file in files:
            name = file.lower()
            index["files"][name] = os.path.join(root, file)

    with open(INDEX_FILE, "w") as f:
        json.dump(index, f)

    print("Index built")


def load_index():
    try:
        with open(INDEX_FILE, "r") as f:
            return json.load(f)
    except:
        return {"apps": {}, "files": {}}
        """
import os
import json
import sys

if getattr(sys, 'frozen', False):
    BASE_DIR = os.environ.get("AVATAR_DATA_DIR", os.path.dirname(sys.executable))
else:
    BASE_DIR = r"C:\AVATAR_APP"

FILE = os.path.join(BASE_DIR, "data", "index.json")

def build_index():
    index = {"apps": {}, "files": {}, "folders": {}}

    # 1. Scan Apps
    paths = [
        "C:\\Program Files", 
        "C:\\Program Files (x86)",
        os.path.join(os.path.expanduser("~"), "AppData", "Local", "Programs")
    ]
    ignore_app_dirs = {"microsoft", "windowsapps", "common files", "microsoft help", "msbuild", "reference assemblies"}

    for base in paths:
        if not os.path.exists(base):
            continue
        for root, dirs, files in os.walk(base):
            # Modify dirs in-place to prune ignored directories
            dirs[:] = [d for d in dirs if d.lower() not in ignore_app_dirs]
            for f in files:
                if f.endswith(".exe"):
                    index["apps"][f.replace(".exe","").lower()] = os.path.join(root, f)

    # 2. Scan All Files on All Drives (excluding system directories)
    import string
    from ctypes import windll

    ignore_file_dirs = {
        ".git", ".github", ".vscode", "__pycache__", "node_modules", 
        "build", "dist", ".gemini", "env", "venv", "appdata", 
        "local settings", "application data", "cookies", "history", 
        "nethood", "printhood", "recent", "sendto", "start menu", 
        "templates", "caches", "cache", "temp", "tmp"
    }
    
    ignore_global_dirs = {
        "windows", "program files", "program files (x86)", 
        "programdata", "system volume information", "$recycle.bin", 
        "$winreagent", "msocache", "config.msi", "recovery", 
        "intel", "amd"
    }

    drives = []
    bitmask = windll.kernel32.GetLogicalDrives()
    for letter in string.ascii_uppercase:
        if bitmask & 1:
            drives.append(f"{letter}:\\")
        bitmask >>= 1

    for base in drives:
        if not os.path.exists(base):
            continue
        try:
            for root, dirs, files in os.walk(base):
                # Prune system/hidden folders in-place
                dirs[:] = [
                    d for d in dirs 
                    if d.lower() not in ignore_global_dirs 
                    and d.lower() not in ignore_file_dirs 
                    and not d.startswith(".")
                ]
                
                # Check if this directory looks like a project folder
                is_project = False
                for f in files:
                    if f.lower() in ["package.json", "pyproject.toml", "cargo.toml", "requirements.txt", "gemfile", "go.mod"]:
                        is_project = True
                        break
                if ".git" in dirs or ".vscode" in dirs or is_project:
                    index["folders"][os.path.basename(root).lower()] = root
                    
                for f in files:
                    index["files"][f.lower()] = os.path.join(root, f)
        except Exception as e:
            print(f"[INDEXER] Error walking {base}: {e}")

    # Ensure data directory exists
    os.makedirs(os.path.dirname(FILE), exist_ok=True)
    with open(FILE, "w", encoding="utf-8") as f:
        json.dump(index, f, indent=4)
    print(f"[INDEXER] Index built successfully. Apps: {len(index['apps'])}, Files: {len(index['files'])}")

def load_index():
    try:
        with open(FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception as e:
        print(f"[INDEXER] Failed to load index, returning empty: {e}")
        return {"apps": {}, "files": {}, "folders": {}}