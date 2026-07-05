import threading
import time
import os
os.environ["HF_HUB_OFFLINE"] = "1"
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

_kokoro_pipeline = None

def speak_text_sapi(text, gender="am_adam"):
    global _kokoro_pipeline
    
    # Map old default placeholders to Adam
    if gender in ["male", "female", "male_sapi", "female_sapi"]:
        gender = "am_adam"
        
    print(f"[SPEAK] Kokoro speaking: {text} (Voice: {gender})")
    
    try:
        import sounddevice as sd
        from kokoro import KPipeline
        import re
        
        if _kokoro_pipeline is None:
            print("[KOKORO] Initializing pipeline...")
            os.environ["HF_HUB_OFFLINE"] = "1"
            _kokoro_pipeline = KPipeline(lang_code='a')
            print("[KOKORO] Pipeline ready.")
            
        # Clean text for smoother speaking
        # 1. Remove code blocks entirely (reading code aloud is slow/unnatural)
        clean_text = re.sub(r'```[\s\S]*?```', ' [Code block] ', text)
        # 2. Remove inline code backticks
        clean_text = re.sub(r'`([^`]+)`', r'\1', clean_text)
        # 3. Remove bold/italic asterisks
        clean_text = re.sub(r'\*+', '', clean_text)
        # 4. Remove markdown links, keeping only text
        clean_text = re.sub(r'\[([^\]]+)\]\([^\)]+\)', r'\1', clean_text)
        
        # Split into sentences to stream output immediately and avoid model truncation limit
        sentences = re.split(r'(?<=[.!?])\s+', clean_text)
        sentences = [s.strip() for s in sentences if s.strip()]
        
        if not sentences:
            return
            
        for sentence in sentences:
            print(f"[KOKORO] Speaking: {sentence}")
            generator = _kokoro_pipeline(sentence, voice=gender, speed=1.0)
            for gs, ps, audio in generator:
                if audio is not None and len(audio) > 0:
                    sd.play(audio, 24000)
                    sd.wait()
                
    except Exception as e:
        print("[KOKORO ERROR] Kokoro failed, falling back to SAPI:", e)
        try:
            import win32com.client
            import pythoncom
            pythoncom.CoInitialize()
            sp_voice = win32com.client.Dispatch("SAPI.SpVoice")
            
            # Enforce male voice on SAPI fallback
            try:
                voices = sp_voice.GetVoices()
                male_voice_index = 0
                for i in range(voices.Count):
                    desc = voices.Item(i).GetDescription().lower()
                    if "david" in desc or "male" in desc or "zira" not in desc:
                        male_voice_index = i
                        break
                sp_voice.Voice = voices.Item(male_voice_index)
            except Exception as voice_err:
                print("SAPI Voice selection failed:", voice_err)
                
            sp_voice.Speak(text, 0)
        except Exception as fallback_err:
            print("[FALLBACK ERROR] SAPI speak failed:", fallback_err)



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