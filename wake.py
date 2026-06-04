"""import queue
import sounddevice as sd
import vosk
import json
import os

q = queue.Queue()

MODEL_PATH = r"C:\AVATAR_APP\model\vosk-model-small-en-us-0.15"  # folder where vosk model is


def callback(indata, frames, time, status):
    q.put(bytes(indata))


def listen_wake_word():

    if not os.path.exists(MODEL_PATH):
        return None

    model = vosk.Model(MODEL_PATH)
    recognizer = vosk.KaldiRecognizer(model, 16000)

    with sd.RawInputStream(
        samplerate=16000,
        blocksize=8000,
        dtype="int16",
        channels=1,
        callback=callback
    ):
        for _ in range(50):  # listen short bursts (non-blocking)
            data = q.get()

            if recognizer.AcceptWaveform(data):
                result = json.loads(recognizer.Result())
                text = result.get("text", "")

                if "avatar" in text:
                    return True

    return False"""

import os
import json
import vosk
import speech_recognition as sr
import state

import sys
if getattr(sys, 'frozen', False):
    BASE_DIR = os.path.dirname(sys.executable)
else:
    BASE_DIR = r"C:\AVATAR_APP"

MODEL_PATH = os.path.join(BASE_DIR, "model")

_vosk_model = None
_vosk_rec = None

def get_vosk_model():
    global _vosk_model, _vosk_rec
    if _vosk_model is None:
        if not os.path.exists(MODEL_PATH):
            print("Wake model not found")
            return None, None
        print("Loading Vosk wake-word model...")
        _vosk_model = vosk.Model(MODEL_PATH)
        _vosk_rec = vosk.KaldiRecognizer(_vosk_model, 16000)
    return _vosk_model, _vosk_rec

def listen_wake_word():
    try:
        model, rec = get_vosk_model()
        if not model or not rec:
            return None

        # Use the same global recognizer singleton to avoid audio driver locking
        from voice import get_recognizer
        r = get_recognizer()

        with sr.Microphone() as source:
            # Listen for a short phrase (timeout of 3s to not block the loop too long)
            audio = r.listen(
                source,
                timeout=3,
                phrase_time_limit=4
            )

        # Process with Vosk offline for speed and offline reliability
        raw_data = audio.get_raw_data(convert_rate=16000, convert_width=2)
        rec.Reset()
        if rec.AcceptWaveform(raw_data):
            res_json = json.loads(rec.Result())
        else:
            res_json = json.loads(rec.FinalResult())
        text = res_json.get("text", "").lower()
        
        if text.strip():
            print(f"[WAKE CHECK] Heard: {text}")

        if any(kw in text for kw in ["avatar", "avator", "avata", "abatar", "wake up", "wake", "start", "activate"]):
            return True

        return False

    except sr.WaitTimeoutError:
        # Normal, no sound detected
        return False
    except Exception as e:
        print("Wake Listen Error:", e)
        return None