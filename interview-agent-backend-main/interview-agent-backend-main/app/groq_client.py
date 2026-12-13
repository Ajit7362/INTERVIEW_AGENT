"""
Thin wrapper around Groq's OpenAI-compatible chat completions API.
Docs: https://console.groq.com/docs/quickstart
"""
import os
import json
import requests

GROQ_API_URL = "https://api.groq.com/openai/v1/chat/completions"
GROQ_MODEL = "openai/gpt-oss-20b"


class GroqError(Exception):
    pass


def call_groq(messages: list[dict], temperature: float = 0.7, json_mode: bool = False) -> str:
    api_key = os.environ.get("GROQ_API_KEY")
    if not api_key:
        raise GroqError(
            "GROQ_API_KEY is not set on the server. Add it as an environment variable."
        )

    payload = {
        "model": GROQ_MODEL,
        "messages": messages,
        "temperature": temperature,
    }
    if json_mode:
        payload["response_format"] = {"type": "json_object"}

    try:
        resp = requests.post(
            GROQ_API_URL,
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
            },
            json=payload,
            timeout=30,
        )
    except requests.exceptions.RequestException as e:
        raise GroqError(f"Couldn't reach Groq API: {e}")

    if resp.status_code != 200:
        raise GroqError(f"Groq API error ({resp.status_code}): {resp.text[:300]}")

    data = resp.json()
    try:
        return data["choices"][0]["message"]["content"]
    except (KeyError, IndexError):
        raise GroqError("Unexpected response shape from Groq API.")


def call_groq_json(messages: list[dict], temperature: float = 0.7) -> dict:
    """Calls Groq expecting a JSON object response, and parses it safely."""
    raw = call_groq(messages, temperature=temperature, json_mode=True)
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        # Fallback: try to salvage JSON if the model wrapped it in markdown fences
        cleaned = raw.strip().strip("`").replace("json\n", "", 1)
        try:
            return json.loads(cleaned)
        except json.JSONDecodeError:
            raise GroqError("Model didn't return valid JSON.")
