from app.exceptions import AiError, ConfigError
from app.config import get_ai_settings
import requests

REQUEST_TIMEOUT = 30

def ask_ai(sys_promt, user_text):
    try:
        settings = get_ai_settings()
    except ConfigError as e:
        raise AiError(e)
    try:
        response = requests.post(
            settings["base_url"].rstrip("/") + "/chat/completions",
            headers={"Authorization": f"Bearer {settings['api_key']}"},
            json ={
                "model": settings["model"],
                "messages": [
                    {"role": "system", "content": sys_promt},
                    {"role": "user", "content": user_text},
                ],
                "temperature": 0,
                "response_format": {"type": "json_object"},
            },
            timeout=REQUEST_TIMEOUT,
        )
        if not response.ok:
            raise AiError(f"AI Error {response.status_code} : {response.text:200}")
        return response.json()["choices"][0]["message"]["content"]
    except (requests.RequestException, ValueError, KeyError, IndexError) as e:
        raise AiError(f"AI request failed: {e}")