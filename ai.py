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
            timeout=45.0
        )

        text = res.json().get("response", "")

        # 🔥 CLEAN OUTPUT
        return text.strip()

    except:
        return "I'm offline but still here."