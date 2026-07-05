import requests

def get_ai_response(prompt):
    try:
        res = requests.post(
            "http://localhost:11434/api/generate",
            json={
                "model": "Avatar",
                "prompt": prompt,
                "stream": False
            },
            timeout=20.0
        )
        res.raise_for_status()
        text = res.json().get("response", "")
        
        if not text.strip():
            raise ValueError("Empty response from local model")
            
        return text.strip()

    except Exception as e:
        print("[AI ERROR] Falling back to offline message:", e)
        return "I'm offline but still here."