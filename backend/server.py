from flask import Flask, jsonify
from flask_cors import CORS

import subprocess
import os
os.environ["HF_HUB_OFFLINE"] = "1"

app = Flask(__name__)
CORS(app)

avatar_process = None

# Shared state used by frontend
avatar_state = {
    "status": "idle",           # idle / listening / thinking / speaking
    "current_command": "",      # what user said
    "current_response": ""      # what AVATAR replied
}

# Queue for commands typed in the Web UI
pending_web_commands = []

# Voice gender state ("male" | "female")
voice_gender = "am_adam"


# ======================================
# HELPER: CHECK IF PROCESS IS STILL RUNNING
# ======================================
def is_process_running():
    global avatar_process

    if avatar_process is None:
        return False

    if avatar_process.poll() is not None:
        # Process has exited
        avatar_process = None
        avatar_state["status"] = "idle"
        return False

    return True


# ======================================
# START AVATAR
# ======================================
@app.route("/start")
def start_avatar():
    global avatar_process

    # If already running, do nothing
    if is_process_running():
        return jsonify({
            "status": "already_running"
        })

    try:
        # IMPORTANT:
        # creationflags=0 ensures the console window is visible.
        # stdout/stderr are NOT redirected so you can see logs.
        avatar_process = subprocess.Popen(
            ["py", "-3.11", "C:/AVATAR_APP/main.py"],
            cwd="C:/AVATAR_APP",
            creationflags=0
        )

        avatar_state["status"] = "listening"
        avatar_state["current_command"] = ""
        avatar_state["current_response"] = "Avatar is online."

        return jsonify({
            "status": "started"
        })

    except Exception as e:
        avatar_process = None
        avatar_state["status"] = "idle"

        return jsonify({
            "status": "error",
            "error": str(e)
        }), 500


# ======================================
# STOP AVATAR
# ======================================
@app.route("/stop")
def stop_avatar():
    global avatar_process

    if not is_process_running():
        return jsonify({
            "status": "not_running"
        })

    try:
        avatar_process.terminate()

        try:
            avatar_process.wait(timeout=5)
        except Exception:
            avatar_process.kill()

        avatar_process = None

        avatar_state["status"] = "idle"
        avatar_state["current_response"] = "Avatar stopped."

        return jsonify({
            "status": "stopped"
        })

    except Exception as e:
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
        stop_avatar()
    except Exception:
        pass

    def self_destruct():
        import time
        time.sleep(0.5)
        os._exit(0)

    import threading
    threading.Thread(target=self_destruct).start()

    return jsonify({
        "status": "shutting_down"
    })



# ======================================
# FRONTEND STATUS
# ======================================
@app.route("/avatar-status")
def avatar_status():
    is_process_running()
    return jsonify({
        "status": avatar_state["status"]
    })


# ======================================
# FRONTEND CURRENT COMMAND
# ======================================
@app.route("/current-command")
def current_command():
    return jsonify({
        "command": avatar_state["current_command"]
    })


# ======================================
# FRONTEND CURRENT RESPONSE
# ======================================
@app.route("/current-response")
def current_response():
    return jsonify({
        "response": avatar_state["current_response"]
    })


# ======================================
# UPDATE STATUS FROM main.py
# Example:
# http://127.0.0.1:5000/set-status/listening
# ======================================
@app.route("/set-status/<value>")
def set_status(value):
    avatar_state["status"] = value

    return jsonify({
        "success": True
    })


# ======================================
# UPDATE CURRENT COMMAND FROM main.py
# Example:
# /set-command/open chrome
# ======================================
@app.route("/set-command/<path:value>")
def set_command(value):
    avatar_state["current_command"] = value

    return jsonify({
        "success": True
    })


# ======================================
# UPDATE CURRENT RESPONSE FROM main.py
# Example:
# /set-response/Opening Chrome
# ======================================
@app.route("/set-response/<path:value>")
def set_response(value):
    avatar_state["current_response"] = value

    return jsonify({
        "success": True
    })


# ======================================
# SEND COMMAND FROM WEB UI
# Example:
# /send-command/open chrome
# ======================================
@app.route("/send-command/<path:value>")
def send_command(value):
    pending_web_commands.append(value)
    return jsonify({
        "success": True
    })


# ======================================
# PULL WEB COMMAND FROM main.py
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
# BASIC STATUS CHECK
# ======================================
@app.route("/status")
def status():
    return jsonify({
        "running": is_process_running()
    })


# ======================================
# RUN SERVER
# ======================================
if __name__ == "__main__":
    app.run(
        host="127.0.0.1",
        port=5000,
        debug=False
    )