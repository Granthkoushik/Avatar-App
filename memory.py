"""import json

FILE = "data/memory.json"

def load_memory():
    try:
        with open(FILE, "r") as f:
            return json.load(f)
    except:
        return {}

def save_memory(data):
    with open(FILE, "w") as f:
        json.dump(data, f)"""

import json
import os
import sys

if getattr(sys, 'frozen', False):
    BASE_DIR = os.environ.get("AVATAR_DATA_DIR", os.path.dirname(sys.executable))
else:
    BASE_DIR = r"C:\AVATAR_APP"

FILE = os.path.join(BASE_DIR, "data", "memory.json")

def load_memory():
    try:
        with open(FILE, "r") as f:
            return json.load(f)
    except:
        return {}

def save_memory(data):
    os.makedirs(os.path.dirname(FILE), exist_ok=True)
    with open(FILE, "w") as f:
        json.dump(data, f)