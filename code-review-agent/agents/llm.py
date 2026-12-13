"""Optional Gemini calls. Returns None with no key or on error, so callers fall back."""
import logging

from config import GEMINI_API_KEY, LLM_MODEL


def ask(prompt):
    if not GEMINI_API_KEY:
        return None
    try:
        from google import genai
        client = genai.Client(api_key=GEMINI_API_KEY)
        return client.models.generate_content(model=LLM_MODEL, contents=prompt).text
    except Exception as e:
        logging.warning("Gemini call failed: %s", e)
        return None


def check_key():
    """Make one real call so a wrong key or model shows a clear message."""
    if not GEMINI_API_KEY:
        return False, "No key found in .env."
    try:
        from google import genai
        client = genai.Client(api_key=GEMINI_API_KEY)
        client.models.generate_content(model=LLM_MODEL, contents="Reply OK")
        return True, f"Key works with {LLM_MODEL}."
    except Exception as e:
        return False, str(e).replace(GEMINI_API_KEY, "***")[:300]
