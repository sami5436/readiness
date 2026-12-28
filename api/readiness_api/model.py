"""Ask a language model for JSON. The only file that knows a model provider exists.

It uses the chat format that Groq, xAI, OpenRouter and others share, so changing provider means
changing three environment variables.
"""

import json
import os
from typing import Any

import httpx2

Message = dict[str, str]

TIMEOUT_SECONDS = 25


class ModelUnavailable(Exception):
    """The model cannot answer now. The message is safe to show to the person who asked."""


def name() -> str:
    return os.environ.get("MODEL_NAME", "openai/gpt-oss-120b")


def complete(messages: list[Message], schema: dict[str, Any]) -> str:
    """Return the model's reply: JSON text that should match the schema."""
    key = os.environ.get("MODEL_API_KEY")
    if not key:
        raise ModelUnavailable("The question box is not connected to a model yet.")
    base = os.environ.get("MODEL_BASE_URL", "https://api.groq.com/openai/v1")
    try:
        response = httpx2.post(
            f"{base}/chat/completions",
            headers={"Authorization": f"Bearer {key}"},
            json={
                "model": name(),
                "messages": messages,
                "temperature": 0,
                "max_completion_tokens": 2000,
                "response_format": {
                    "type": "json_schema",
                    "json_schema": {"name": "plan", "strict": True, "schema": schema},
                },
            },
            timeout=TIMEOUT_SECONDS,
        )
        response.raise_for_status()
        return str(response.json()["choices"][0]["message"]["content"])
    except httpx2.HTTPStatusError as error:
        if error.response.status_code == 429:
            raise ModelUnavailable(
                "The free question limit is used up for now. Wait a minute and try again."
            ) from error
        raise ModelUnavailable("The model could not answer. Try again in a moment.") from error
    except (httpx2.HTTPError, json.JSONDecodeError, KeyError, IndexError) as error:
        raise ModelUnavailable("The model did not answer. Try again in a moment.") from error
