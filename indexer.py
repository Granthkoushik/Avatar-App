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
    index = {"apps": {}, "files": {}}

    # 1. Scan Apps
    paths = ["C:\\Program Files", "C:\\Program Files (x86)"]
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

    # 2. Scan User Files
    user = os.path.expanduser("~")
    user_subdirs = ["Desktop", "Documents", "Downloads", "Pictures", "Music", "Videos"]
    targets = [os.path.join(user, sd) for sd in user_subdirs]
    targets.append("C:\\AVATAR_APP")

    ignore_file_dirs = {".git", ".github", ".vscode", "__pycache__", "node_modules", "build", "dist", ".gemini", "env", "venv"}

    for base in targets:
        if not os.path.exists(base):
            continue
        for root, dirs, files in os.walk(base):
            dirs[:] = [d for d in dirs if d.lower() not in ignore_file_dirs and not d.startswith(".")]
            for f in files:
                index["files"][f.lower()] = os.path.join(root, f)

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
        return {"apps": {}, "files": {}}