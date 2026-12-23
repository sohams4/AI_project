
import os
import requests
import streamlit as st

from dotenv import load_dotenv

load_dotenv(override=False)


def get_config(key, default=None):
    try:
        return st.secrets.get(key, os.getenv(key, default))
    except Exception:
        return os.getenv(key, default)


GEMINI_API_KEY = get_config("GEMINI_API_KEY")

GEMINI_MODEL = get_config(
    "GEMINI_MODEL",
    "gemini-2.5-flash"
)

GEMINI_API_URL = (
    "https://generativelanguage.googleapis.com/"
    "v1beta/models/"
    f"{GEMINI_MODEL}:generateContent"
)


def generate_response(prompt):

    if not GEMINI_API_KEY:
        raise ValueError("Gemini API key is missing.")

    if not isinstance(prompt, str) or not prompt.strip():
        raise ValueError("Prompt cannot be empty.")

    headers = {
        "Content-Type": "application/json",
        "x-goog-api-key": GEMINI_API_KEY
    }

    payload = {
        "contents": [{
            "parts": [{"text": prompt}]
        }],
        "generationConfig": {
            "temperature": 0.2,
            "maxOutputTokens": 1024
        }
    }

    try:
        response = requests.post(
            GEMINI_API_URL,
            headers=headers,
            json=payload,
            timeout=60
        )

        if not response.ok:
            # Keep useful API diagnostics without exposing credentials.
            try:
                error_data = response.json()
                message = error_data.get(
                    "error", {}
                ).get("message", "Unknown API error")
            except ValueError:
                message = "Unable to read API error response."

            raise RuntimeError(
                f"Gemini HTTP {response.status_code}: {message}"
            )

        data = response.json()

        candidates = data.get("candidates", [])

        if not candidates:
            raise RuntimeError(
                "Gemini returned no response candidates."
            )

        parts = candidates[0].get(
            "content", {}
        ).get("parts", [])

        answer = "".join(
            part.get("text", "")
            for part in parts
            if "text" in part
        ).strip()

        if not answer:
            raise RuntimeError(
                "Gemini returned an empty response."
            )

        return answer

    except requests.exceptions.Timeout as error:
        raise RuntimeError(
            "Gemini API request timed out."
        ) from error

    except requests.exceptions.RequestException as error:
        raise RuntimeError(
            "Unable to connect to Gemini API."
        ) from error


if __name__ == "__main__":

    print("DATAPILOT AI - GEMINI TEST")

    try:
        answer = generate_response(
            "Explain retail data analytics in two sentences."
        )
        print(answer)
        print("GEMINI CONNECTION SUCCESSFUL!")

    except Exception as error:
        print("GEMINI CONNECTION FAILED:")
        print(error)
