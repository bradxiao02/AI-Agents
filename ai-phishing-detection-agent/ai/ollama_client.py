
"""Local Ollama client for PhishShield AI."""

import requests

from config.settings import OLLAMA_BASE_URL, OLLAMA_MODEL


class OllamaError(Exception):
    """Raised when the local Ollama service cannot complete a request."""


class OllamaClient:
    """Communicate with a locally running Ollama instance."""

    def __init__(
        self,
        base_url: str = OLLAMA_BASE_URL,
        model: str = OLLAMA_MODEL,
        timeout: int = 120,
    ):
        if not isinstance(base_url, str) or not base_url.strip():
            raise ValueError("Ollama base URL cannot be empty.")

        if not isinstance(model, str) or not model.strip():
            raise ValueError("Ollama model name cannot be empty.")

        if not isinstance(timeout, int) or timeout < 1:
            raise ValueError("Timeout must be a positive integer.")

        self.base_url = base_url.rstrip("/")
        self.model = model.strip()
        self.timeout = timeout

        self.session = requests.Session()

    def is_available(self) -> bool:
        """Check whether the Ollama service is reachable."""

        try:
            response = self.session.get(
                f"{self.base_url}/api/tags",
                timeout=5,
            )

            return response.status_code == 200

        except requests.RequestException:
            return False

    def list_models(self) -> list[str]:
        """Return locally available Ollama model names."""

        try:
            response = self.session.get(
                f"{self.base_url}/api/tags",
                timeout=10,
            )

            response.raise_for_status()
            data = response.json()

            if not isinstance(data, dict):
                raise OllamaError("Invalid Ollama model response.")

            models = data.get("models", [])

            if not isinstance(models, list):
                raise OllamaError("Invalid Ollama model list.")

            return [
                item["name"]
                for item in models
                if isinstance(item, dict)
                and isinstance(item.get("name"), str)
                and item["name"]
            ]

        except requests.RequestException as exc:
            raise OllamaError(
                "Unable to retrieve local Ollama models."
            ) from exc

        except ValueError as exc:
            raise OllamaError(
                "Ollama returned invalid model data."
            ) from exc

    def generate(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.2,
    ) -> str:
        """Generate a JSON-formatted response using Ollama."""

        if not isinstance(system_prompt, str) or not system_prompt.strip():
            raise ValueError("System prompt cannot be empty.")

        if not isinstance(user_prompt, str) or not user_prompt.strip():
            raise ValueError("User prompt cannot be empty.")

        if (
            not isinstance(temperature, (int, float))
            or isinstance(temperature, bool)
            or not 0 <= temperature <= 2
        ):
            raise ValueError("Temperature must be between 0 and 2.")

        payload = {
            "model": self.model,
            "messages": [
                {
                    "role": "system",
                    "content": system_prompt,
                },
                {
                    "role": "user",
                    "content": user_prompt,
                },
            ],
            "stream": False,
            "format": "json",
            "options": {
                "temperature": temperature,
            },
        }

        try:
            response = self.session.post(
                f"{self.base_url}/api/chat",
                json=payload,
                timeout=self.timeout,
            )

            response.raise_for_status()
            data = response.json()

            if not isinstance(data, dict):
                raise OllamaError("Ollama returned an invalid response.")

            message = data.get("message")

            if not isinstance(message, dict):
                raise OllamaError("Ollama response has no message object.")

            content = message.get("content")

            if not isinstance(content, str) or not content.strip():
                raise OllamaError("Ollama returned an empty response.")

            return content

        except requests.Timeout as exc:
            raise OllamaError(
                "Ollama request timed out."
            ) from exc

        except requests.ConnectionError as exc:
            raise OllamaError(
                "Cannot connect to the local Ollama service."
            ) from exc

        except requests.RequestException as exc:
            raise OllamaError(
                "Ollama request failed."
            ) from exc

        except ValueError as exc:
            raise OllamaError(
                "Ollama returned invalid JSON."
            ) from exc
