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

        # Try Google first (needs internet) with strict 2.0s timeout to prevent hanging
        try:
            import socket
            old_timeout = socket.getdefaulttimeout()
            try:
                socket.setdefaulttimeout(2.0)
                command = r.recognize_google(audio).lower()
            finally:
                socket.setdefaulttimeout(old_timeout)
                
            if command.strip():
                state.current_command = command
                print("You:", command)
                return command
            else:
                raise Exception("Empty transcription from Google")

        except Exception as e:
            # Google failed, timed out, or returned UnknownValueError/RequestError.
            # Try offline Vosk which is fast and highly accurate.
            print(f"⚠️ Google STT fallback ({type(e).__name__}), running offline Vosk...")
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
            return ""

    except sr.WaitTimeoutError:
        # No speech detected within timeout — normal, just loop back
        return ""

    except Exception as e:
        print("🎙️ Listen Error:", e)
        return ""