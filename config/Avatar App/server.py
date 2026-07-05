from flask import Flask, jsonify
from flask_cors import CORS
import threading

import sys
import os
os.environ["HF_HUB_OFFLINE"] = "1"

# Static imports for PyInstaller to package dependencies of dynamically loaded disk scripts
import requests
import speech_recognition
import pyaudio
import vosk
import sounddevice
import pyautogui
import pythoncom
import win32com.client
import kokoro
import soundfile
import torchaudio

if getattr(sys, 'frozen', False):
    BASE_DIR = os.path.dirname(sys.executable)
    sys.path.append(BASE_DIR)
    log_path = os.path.join(os.environ.get("AVATAR_DATA_DIR", BASE_DIR), "backend_log.txt")
else:
    BASE_DIR = r"C:\AVATAR_APP"
    sys.path.append(BASE_DIR)
    log_path = r"C:\Users\grant\.gemini\antigravity-ide\brain\a9748d2b-1940-4d39-a649-6eae473d29ee\backend_log.txt"

# Redirect output to a log file for real-time diagnostics
try:
    log_file = open(log_path, "w", encoding="utf-8", buffering=1)
    sys.stdout = log_file
    sys.stderr = log_file
    print("[LOG] Logger initialized successfully.")
except Exception as e:
    pass

# Import your shared state and main backend
import state
import main

app = Flask(__name__)
CORS(app)

# Prevent starting AVATAR more than once
avatar_started = False

# Queue for commands typed in the Web UI
pending_web_commands = []

# Voice gender state ("male" | "female")
voice_gender = "am_adam"


# ======================================
# START AVATAR
# ======================================
@app.route("/start")
def start_avatar():
    global avatar_started

    try:
        if not avatar_started:
            avatar_started = True

            print("[SERVER] Starting AVATAR backend thread...")

            # Initialize state
            state.running = True
            state.is_active = True
            state.is_thinking = False
            state.is_speaking = False
            state.ui_status = "listening"
            state.current_command = ""
            state.current_response = "Avatar is online."
            
            # Reset smart sleep variables
            import time
            state.last_interaction = time.time()
            state.awaiting_sleep_confirmation = False
            state.sleep_asked_time = 0

            # Start main.main() in a background thread
            threading.Thread(
                target=main.main,
                daemon=True
            ).start()

        else:
            print("[SERVER] AVATAR already started. Reactivating...")

            # Reactivate without creating a second thread
            state.is_active = True
            state.ui_status = "listening"
            state.current_response = "Avatar is online."
            
            # Reset smart sleep variables
            import time
            state.last_interaction = time.time()
            state.awaiting_sleep_confirmation = False
            state.sleep_asked_time = 0

        return jsonify({
            "status": "started"
        })

    except Exception as e:
        print(f"[SERVER ERROR] {e}")

        state.is_active = False
        state.ui_status = "idle"
        state.current_response = "Failed to start Avatar."

        return jsonify({
            "status": "error",
            "error": str(e)
        }), 500


# ======================================
# STOP / PAUSE AVATAR
# ======================================
@app.route("/stop")
def stop_avatar():
    try:
        print("[SERVER] Pausing AVATAR...")

        state.is_active = False
        state.is_thinking = False
        state.is_speaking = False
        state.ui_status = "idle"
        state.current_command = ""
        state.current_response = "Avatar paused."

        return jsonify({
            "status": "stopped"
        })

    except Exception as e:
        print(f"[SERVER ERROR] {e}")

        return jsonify({
            "status": "error",
            "error": str(e)
        }), 500


# ======================================
# SHUTDOWN SERVER & AVATAR
# ======================================
@app.route("/shutdown")
def shutdown():
    try:
        print("[SERVER] Shutting down AVATAR and Flask server...")
        
        # Stop main.py loops
        state.running = False
        state.is_active = False
        state.is_thinking = False
        state.is_speaking = False
        state.ui_status = "idle"
        
    except Exception as e:
        print(f"[SERVER ERROR] Error during state cleanup: {e}")
        
    def self_destruct():
        import time
        time.sleep(0.5)
        print("[SERVER] Exiting process.")
        os._exit(0)
        
    import threading
    threading.Thread(target=self_destruct).start()
    
    return jsonify({
        "status": "shutting_down"
    })



# ======================================
# CURRENT STATUS
# Returns: listening | thinking | speaking | idle
# ======================================
@app.route("/avatar-status")
def avatar_status():
    try:
        if not getattr(state, "is_active", False):
            status = "idle"

        elif getattr(state, "ui_status", None) in (
            "listening",
            "thinking",
            "speaking"
        ):
            # Most accurate status set directly by main.py
            status = state.ui_status

        elif getattr(state, "is_thinking", False):
            status = "thinking"

        elif getattr(state, "is_speaking", False):
            status = "speaking"

        else:
            status = "listening"

        return jsonify({
            "status": status
        })

    except Exception as e:
        print(f"[SERVER ERROR] {e}")

        return jsonify({
            "status": "idle"
        })


# ======================================
# SET STATUS FROM main.py
# ======================================
@app.route("/set-status/<value>")
def set_status(value):
    state.ui_status = value
    print(f"[STATUS] {value}")

    return jsonify({
        "success": True
    })


# ======================================
# SET COMMAND FROM main.py
# ======================================
@app.route("/set-command/<path:value>")
def set_command_route(value):
    from urllib.parse import unquote
    state.current_command = unquote(value)
    return jsonify({
        "success": True
    })


# ======================================
# SET RESPONSE FROM main.py
# ======================================
@app.route("/set-response/<path:value>")
def set_response_route(value):
    from urllib.parse import unquote
    state.current_response = unquote(value)
    return jsonify({
        "success": True
    })


# ======================================
# GET CURRENT COMMAND
# ======================================

@app.route("/current-command")
def current_command():
    return jsonify({
        "command": getattr(state, "current_command", "")
    })


# ======================================
# GET CURRENT RESPONSE
# ======================================
@app.route("/current-response")
def current_response():
    return jsonify({
        "response": getattr(state, "current_response", "")
    })


# ======================================
# BASIC STATUS CHECK
# ======================================
@app.route("/status")
def status():
    return jsonify({
        "running": getattr(state, "is_active", False)
    })


# ======================================
# SEND COMMAND FROM WEB UI
# ======================================
@app.route("/send-command/<path:value>")
def send_command(value):
    pending_web_commands.append(value)
    return jsonify({
        "success": True
    })


# ======================================
# PULL WEB COMMAND
# ======================================
@app.route("/get-web-command")
def get_web_command():
    if pending_web_commands:
        cmd = pending_web_commands.pop(0)
        return jsonify({
            "command": cmd
        })
    return jsonify({
        "command": ""
    })


# ======================================
# SET AND GET VOICE GENDER
# ======================================
@app.route("/set-voice/<value>")
def set_voice(value):
    global voice_gender
    voice_gender = value
    try:
        import state
        state.voice_gender = value
    except Exception as e:
        print("Failed to set state voice:", e)
    return jsonify({
        "success": True
    })


@app.route("/get-voice")
def get_voice():
    global voice_gender
    return jsonify({
        "voice": voice_gender
    })


# ======================================
# RUN SERVER
# ======================================
if __name__ == "__main__":
    print("[SERVER] Flask backend starting on http://127.0.0.1:5000")

    app.run(
        host="127.0.0.1",
        port=5000,
        debug=False,
        use_reloader=False
    )