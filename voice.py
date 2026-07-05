import speech_recognition as sr
import state


# =========================================
# 🔊 SPEAK — queue text for speaker loop
# =========================================
def speak(text):
    state.is_speaking = True
    state.current_response = text
    print("AVATAR:", text)
    state.speak_queue.append(text)


# =========================================
# 🎙️ RECOGNIZER SINGLETON
# =========================================
_recognizer = None
_ambient_adjusted = False

def get_recognizer():
    global _recognizer, _ambient_adjusted
    if _recognizer is None:
        _recognizer = sr.Recognizer()
        _recognizer.energy_threshold = 300
        _recognizer.dynamic_energy_threshold = True
        _recognizer.pause_threshold = 0.8      # wait 0.8s of silence before stopping
        
        # Adjust for ambient noise once on startup to set a stable threshold
        try:
            with sr.Microphone() as source:
                print("Calibrating microphone for ambient noise (1.0s)...")
                _recognizer.adjust_for_ambient_noise(source, duration=1.0)
            # Cap threshold to keep it sensitive even in noisy rooms
            if _recognizer.energy_threshold > 600:
                _recognizer.energy_threshold = 600
            elif _recognizer.energy_threshold < 150:
                _recognizer.energy_threshold = 150
            _ambient_adjusted = True
            print(f"[VOICE] Microphone calibrated. Baseline threshold: {_recognizer.energy_threshold}")
        except Exception as e:
            print("[VOICE] Warning: Ambient noise calibration failed:", e)
            
    return _recognizer


# =========================================
# 🎙️ LISTEN — capture and recognise voice
# =========================================
def listen():

    # Don't listen while speaking
    if state.is_speaking:
        return ""

    r = get_recognizer()

    try:
        with sr.Microphone() as source:
            print("🎙️ Listening...")
            audio = r.listen(
                source,
                timeout=8,            # wait up to 8s for speech to start
                phrase_time_limit=10  # max 10s per phrase
            )

        # 1. Try Google STT first (high accuracy, requires internet)
        try:
            import socket
            old_timeout = socket.getdefaulttimeout()
            try:
                socket.setdefaulttimeout(3.0)
                command = r.recognize_google(audio).lower()
            finally:
                socket.setdefaulttimeout(old_timeout)
                
            if command.strip():
                state.current_command = command
                print("You (Google):", command)
                return command
        except sr.UnknownValueError:
            # Silence or unintelligible speech - don't fallback to Vosk, just return empty
            print("🎙️ Google STT: Unintelligible or silence")
            return ""
        except (sr.RequestError, Exception) as e:
            # Network issue or request error -> fall back to offline Vosk!
            print(f"⚠️ Google STT failed ({type(e).__name__}), falling back to offline Vosk...")
            try:
                import json
                from wake import get_vosk_model
                model, rec = get_vosk_model()
                if model and rec:
                    raw_data = audio.get_raw_data(convert_rate=16000, convert_width=2)
                    rec.Reset()
                    if rec.AcceptWaveform(raw_data):
                        res_json = json.loads(rec.Result())
                    else:
                        res_json = json.loads(rec.FinalResult())
                    command = res_json.get("text", "").lower()
                    if command.strip():
                        state.current_command = command
                        print("You (offline-vosk):", command)
                        return command
            except Exception as vosk_err:
                print("⚠️ Vosk offline recognition failed:", vosk_err)

    except sr.WaitTimeoutError:
        # No speech detected within timeout — normal, just loop back
        return ""

    except Exception as e:
        print("🎙️ Listen Error:", e)
        return ""