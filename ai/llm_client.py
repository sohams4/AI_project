
import os
import requests

from dotenv import load_dotenv


# Load project environment variables
load_dotenv(override=False)


# Gemini configuration
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
GEMINI_MODEL = os.getenv(
    "GEMINI_MODEL",
    "gemini-2.5-flash"
)

GEMINI_API_URL = (
    "https://generativelanguage.googleapis.com/v1beta/"
    f"models/{GEMINI_MODEL}:generateContent"
)


def generate_response(prompt):
    """
    Send a text prompt to Gemini and return its response.
    """

    if not GEMINI_API_KEY:
        raise ValueError(
            "Gemini API key is missing. Check your .env file."
        )

    if not isinstance(prompt, str) or not prompt.strip():
        raise ValueError("Prompt cannot be empty.")

    headers = {
        "Content-Type": "application/json",
        "x-goog-api-key": GEMINI_API_KEY
    }

    payload = {
        "contents": [
            {
                "parts": [
                    {"text": prompt}
                ]
            }
        ],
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
            raise RuntimeError(
                f"Gemini API request failed "
                f"(HTTP {response.status_code}). "
                "Check your API key, model access and usage limits."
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

        generated_text = "".join(
            part.get("text", "")
            for part in parts
            if "text" in part
        ).strip()

        if not generated_text:
            raise RuntimeError(
                "Gemini returned an empty text response."
            )

        return generated_text

    except requests.exceptions.Timeout as error:
        raise RuntimeError(
            "Gemini API request timed out."
        ) from error

    except requests.exceptions.RequestException as error:
        raise RuntimeError(
            "Unable to connect to Gemini API. "
            "Check your internet connection."
        ) from error


# Manual connection test
if __name__ == "__main__":

    print("\nDATAPILOT AI - GEMINI CONNECTION TEST")

    try:
        answer = generate_response(
            "Explain what data analytics means in two sentences."
        )

        print("\nGemini response:")
        print(answer)

        print("\nGEMINI CONNECTION SUCCESSFUL!")

    except Exception as error:
        print("\nGEMINI CONNECTION FAILED:")
        print(error)
