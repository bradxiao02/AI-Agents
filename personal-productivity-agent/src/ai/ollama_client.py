
import requests

from config.settings import (
    OLLAMA_BASE_URL,
    OLLAMA_MODEL,
    AI_TIMEOUT,
)


class OllamaError(Exception):
    """Raised when the local AI service cannot complete a request."""
    pass


def check_ollama_connection():
    """Check whether the Ollama service is available."""

    try:
        response = requests.get(
            f"{OLLAMA_BASE_URL}/api/tags",
            timeout=10,
        )

        response.raise_for_status()

        models = response.json().get("models", [])

        return {
            "connected": True,
            "models": [model.get("name") for model in models],
            "configured_model_available": any(
                model.get("name", "").startswith(OLLAMA_MODEL)
                for model in models
            ),
        }

    except requests.RequestException as error:
        return {
            "connected": False,
            "models": [],
            "configured_model_available": False,
            "error": str(error),
        }


def generate_response(
    prompt,
    system_prompt=None,
    temperature=0.4,
):
    """Generate a response using the configured Ollama model."""

    if not isinstance(prompt, str) or not prompt.strip():
        raise ValueError("Prompt cannot be empty.")

    messages = []

    if system_prompt:
        messages.append({
            "role": "system",
            "content": system_prompt,
        })

    messages.append({
        "role": "user",
        "content": prompt.strip(),
    })

    payload = {
        "model": OLLAMA_MODEL,
        "messages": messages,
        "stream": False,
        "options": {
            "temperature": temperature,
        },
    }

    try:
        response = requests.post(
            f"{OLLAMA_BASE_URL}/api/chat",
            json=payload,
            timeout=AI_TIMEOUT,
        )

        response.raise_for_status()

        result = response.json()
        content = result.get("message", {}).get("content", "")

        if not content.strip():
            raise OllamaError("The AI returned an empty response.")

        return content.strip()

    except requests.Timeout as error:
        raise OllamaError(
            "The AI request timed out. Try again."
        ) from error

    except requests.ConnectionError as error:
        raise OllamaError(
            "Cannot connect to Ollama. Make sure Ollama is running."
        ) from error

    except requests.HTTPError as error:
        raise OllamaError(
            f"Ollama returned an HTTP error: {error}"
        ) from error

    except requests.RequestException as error:
        raise OllamaError(
            f"AI request failed: {error}"
        ) from error

    except (ValueError, KeyError) as error:
        raise OllamaError(
            "Could not interpret the AI response."
        ) from error
