
import os
import time
import requests

from dotenv import load_dotenv

# Load project environment variables
load_dotenv(override=True)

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
    Send a prompt to Gemini with automatic retry handling.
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
            "maxOutputTokens": 2048
        }
    }

    max_attempts = 3

    for attempt in range(max_attempts):

        try:
            response = requests.post(
                GEMINI_API_URL,
                headers=headers,
                json=payload,
                timeout=90
            )

            # Retry temporary server or rate-limit errors
            if response.status_code in (429, 500, 502, 503, 504):

                if attempt < max_attempts - 1:

                    wait_time = 2 ** attempt

                    print(
                        f"Gemini temporarily unavailable "
                        f"(HTTP {response.status_code}). "
                        f"Retrying in {wait_time} seconds..."
                    )

                    time.sleep(wait_time)
                    continue

                raise RuntimeError(
                    f"Gemini API failed after {max_attempts} "
                    f"attempts (HTTP {response.status_code}). "
                    f"Details: {response.text[:500]}"
                )

            if not response.ok:
                raise RuntimeError(
                    f"Gemini API request failed "
                    f"(HTTP {response.status_code}). "
                    f"Details: {response.text[:500]}"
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

            if attempt < max_attempts - 1:
                time.sleep(2 ** attempt)
                continue

            raise RuntimeError(
                "Gemini API timed out after multiple attempts."
            ) from error

        except requests.exceptions.RequestException as error:

            if attempt < max_attempts - 1:
                time.sleep(2 ** attempt)
                continue

            raise RuntimeError(
                "Unable to connect to Gemini API."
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
