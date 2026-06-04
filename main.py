import threading
import time
import os
import requests

import state

from voice import listen, speak
from commands import process_command
from wake import listen_wake_word


# =========================================
# 🔥 UPDATE UI STATUS
# =========================================
def set_status(value):

    try:

        requests.get(
            f"http://127.0.0.1:5000/set-status/{value}",
            timeout=1
        )

    except:
        pass


def set_command(value):

    try:

        from urllib.parse import quote
        requests.get(
            f"http://127.0.0.1:5000/set-command/{quote(value)}",
            timeout=1
        )

    except:
        pass


def set_response(value):

    try:

        from urllib.parse import quote
        requests.get(
            f"http://127.0.0.1:5000/set-response/{quote(value)}",
            timeout=1
        )

    except:
        pass


# =========================================
# 🔊 SPEECH SYNTHESIS HELPER (COM / SAPI5)
# =========================================
_sp_voice = None
_last_voice_gender = None

def speak_text_sapi(text, gender="female"):
    global _sp_voice, _last_voice_gender
    try:
        import pythoncom
        pythoncom.CoInitialize()
    except Exception:
        pass

    try:
        import win32com.client
        if _sp_voice is None:
            _sp_voice = win32com.client.Dispatch("SAPI.SpVoice")
            _last_voice_gender = None

        if _last_voice_gender != gender:
            selected_token = None
            
            # 1. Search in standard SAPI5 voices first
            try:
                cat = win32com.client.Dispatch("SAPI.SpObjectTokenCategory")
                cat.SetId(r"HKEY_LOCAL_MACHINE\SOFTWARE\Microsoft\Speech\Voices")
                for token in cat.EnumerateTokens():
                    try:
                        attr = token.GetAttribute("Gender") or ""
                        if attr.lower() == gender.lower():
                            selected_token = token
                            break
                    except:
                        pass
            except:
                pass

            # 2. Search in Speech_OneCore voices fallback (unlocks George and Ravi!)
            if selected_token is None:
                try:
                    cat = win32com.client.Dispatch("SAPI.SpObjectTokenCategory")
                    cat.SetId(r"HKEY_LOCAL_MACHINE\SOFTWARE\Microsoft\Speech_OneCore\Voices")
                    for token in cat.EnumerateTokens():
                        try:
                            attr = token.GetAttribute("Gender") or ""
                            if attr.lower() == gender.lower():
                                selected_token = token
                                break
                        except:
                            pass
                except:
                    pass

            if selected_token is not None:
                _sp_voice.Voice = selected_token
                print(f"[SPEAK] Selected Voice: {selected_token.GetDescription()} ({gender})")
            _last_voice_gender = gender

        _sp_voice.Speak(text, 0)
    except Exception as e:
        print("SAPI Speak Error:", e)
        # Fallback to standard os.system PowerShell call if COM fails
        try:
            gender_val = 2 if gender == "female" else 1
            safe = text.replace("'", "").replace('"', "").replace("\n", " ")
            os.system(
                f'powershell -Command "Add-Type -AssemblyName System.Speech; '
                f'$s = New-Object System.Speech.Synthesis.SpeechSynthesizer; '
                f'$s.SelectVoiceByHints({gender_val}); '
                f'$s.Speak(\'{safe}\')"'
            )
        except Exception as fallback_err:
            print("Speech Fallback Error:", fallback_err)


# =========================================
# 🔊 SPEAKER LOOP
# =========================================
def speaker_loop():

    while state.running:

        try:

            if state.speak_queue:

                text = state.speak_queue.pop(0)

                state.is_speaking = True
                state.is_thinking = False              # ← ADDED: thinking is done
                state.current_response = text          # ← ADDED: show response in UI

                # 🔥 UI STATUS
                set_status("speaking")
                set_response(text)

                print("SPEAKING:", text)

                gender = getattr(state, "voice_gender", "female")
                speak_text_sapi(text, gender)

                state.is_speaking = False

                # 🔥 BACK TO LISTENING
                set_status("listening")

            else:

                time.sleep(0.1)

        except Exception as e:

            print("Speaker Error:", e)


# =========================================
# 🎙️ LISTENER LOOP
# =========================================
def listener_loop():

    while state.running:

        try:

            if state.is_active and not state.is_speaking:

                # 🔥 LISTENING STATUS
                set_status("listening")

                cmd = listen()

                if cmd and cmd.strip():

                    state.last_interaction = time.time()

                    state.awaiting_sleep_confirmation = False

                    state.current_command = cmd        # ← ADDED: show what user said in UI
                    set_command(cmd)

                    # 🔥 USER FINISHED SPEAKING — NOW AI IS THINKING
                    state.is_thinking = True           # ← ADDED: flag thinking
                    set_status("thinking")

                    process_command(cmd)

                    state.is_thinking = False          # ← ADDED: thinking done after process

            else:

                time.sleep(0.3)

        except Exception as e:

            print("Listener Error:", e)


# =========================================
# 🔥 WAKE LOOP
# =========================================
def wake_loop():

    printed = False

    while state.running:

        try:

            if not state.is_active:

                if not printed:

                    print("Waiting for wake word...")

                    printed = True

                res = listen_wake_word()

                if res:

                    print("WAKE DETECTED")

                    state.is_active = True

                    set_status("listening")

                    speak("Yes GK")

                    state.last_interaction = time.time()

                    printed = False

            else:

                time.sleep(0.5)

        except Exception as e:

            print("Wake Error:", e)

            time.sleep(1)


# =========================================
# 😴 SMART SLEEP
# =========================================
def auto_sleep():

    while state.running:

        now = time.time()

        # 🔥 ASK ONLY AFTER 3 MINUTES
        if (
            state.is_active
            and not state.awaiting_sleep_confirmation
            and not state.is_speaking
            and now - state.last_interaction > 180
        ):

            speak("Do you want me to stay awake?")

            state.awaiting_sleep_confirmation = True

            state.sleep_asked_time = now

        # 🔥 WAIT 60 SEC
        if state.awaiting_sleep_confirmation:

            if now - state.sleep_asked_time > 60:

                speak("Going to sleep")

                state.is_active = False

                state.awaiting_sleep_confirmation = False

                state.last_sleep_time = now

                set_status("idle")

        time.sleep(5)


# =========================================
# 🌐 WEB COMMAND POLL LOOP
# =========================================
def web_command_loop():

    while state.running:

        try:

            # Sync voice gender from backend
            try:
                voice_res = requests.get("http://127.0.0.1:5000/get-voice", timeout=1)
                if voice_res.status_code == 200:
                    state.voice_gender = voice_res.json().get("voice", "female")
            except:
                pass

            if state.is_active and not state.is_speaking and not state.is_thinking:

                res = requests.get("http://127.0.0.1:5000/get-web-command", timeout=2)

                if res.status_code == 200:

                    cmd = res.json().get("command", "")

                    if cmd:

                        state.last_interaction = time.time()

                        state.awaiting_sleep_confirmation = False

                        state.current_command = cmd

                        set_command(cmd)

                        state.is_thinking = True

                        set_status("thinking")

                        process_command(cmd)

                        state.is_thinking = False

            time.sleep(0.5)

        except Exception as e:

            time.sleep(1)


# =========================================
# 🚀 MAIN
# =========================================
def main():

    print("🔥 AVATAR STARTING...")

    state.is_active = True

    state.last_interaction = time.time()
    state.awaiting_sleep_confirmation = False
    state.sleep_asked_time = 0

    # 🔥 INITIAL STATUS
    set_status("listening")
    set_response("Avatar ready")

    threading.Thread(
        target=speaker_loop,
        daemon=True
    ).start()

    threading.Thread(
        target=listener_loop,
        daemon=True
    ).start()

    threading.Thread(
        target=wake_loop,
        daemon=True
    ).start()

    threading.Thread(
        target=auto_sleep,
        daemon=True
    ).start()

    threading.Thread(
        target=web_command_loop,
        daemon=True
    ).start()

    # Start background file indexing on startup
    from indexer import build_index
    threading.Thread(
        target=build_index,
        daemon=True
    ).start()

    speak("Avatar ready")

    print("🔥 AVATAR READY")

    try:

        while True:

            time.sleep(1)

    except KeyboardInterrupt:

        state.running = False

        set_status("idle")
        set_response("Avatar stopped")

        print("Shutting down...")


# =========================================
# ▶️ START
# =========================================
if __name__ == "__main__":

    main()