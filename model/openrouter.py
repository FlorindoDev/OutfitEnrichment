import json
import os
from pathlib import Path
from typing import Any
from urllib.error import HTTPError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen

from .contracts import DecisionQuestions, DecisionState

_ENV_FILE = Path(".env")
_DEFAULT_BASE_URL = "https://openrouter.ai/api"


def _env_file_values() -> dict[str, str]:
    try:
        lines = _ENV_FILE.read_text(encoding="utf-8-sig").splitlines()
    except FileNotFoundError:
        return {}

    values = {}
    for line in lines:
        name, separator, value = line.partition("=")
        name = name.strip()
        if separator and name in ("OPENROUTER_API_KEY", "OPENROUTER_BASE_URL"):
            value = value.strip()
            if len(value) >= 2 and value[0] == value[-1] and value[0] in {"'", '"'}:
                value = value[1:-1]
            values[name] = value
    return values


class OpenRouterLDM:
    def __init__(self, model_name: str, *, api_key: str | None = None) -> None:
        self.model_name = model_name.strip()
        if not self.model_name:
            raise ValueError("A model name is required.")

        config = _env_file_values()
        key = api_key if api_key is not None else os.getenv(
            "OPENROUTER_API_KEY", config.get("OPENROUTER_API_KEY", "")
        )
        self._api_key = key.strip()
        if not self._api_key or any(char.isspace() for char in self._api_key):
            raise ValueError("Set OPENROUTER_API_KEY or pass a valid api_key.")

        base_url = os.getenv(
            "OPENROUTER_BASE_URL", config.get("OPENROUTER_BASE_URL", _DEFAULT_BASE_URL)
        ).strip().rstrip("/")
        parsed = urlsplit(base_url)
        if parsed.scheme not in {"http", "https"} or not parsed.hostname or parsed.query or parsed.fragment:
            raise ValueError("OPENROUTER_BASE_URL must be an absolute HTTP(S) base URL.")
        self._decisions_url = f"{base_url}/alpha/decisions"

    def decide(self, state: DecisionState, questions: DecisionQuestions) -> dict[str, Any]:
        if not questions:
            raise ValueError("At least one decision question is required.")

        payload = {"model": self.model_name, "state": state, "questions": questions}
        request = Request(
            self._decisions_url,
            data=json.dumps(payload, allow_nan=False).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        request.add_unredirected_header("Authorization", f"Bearer {self._api_key}")

        try:
            with urlopen(request, timeout=60) as response:
                result = json.load(response)
        except HTTPError as error:
            message = error.reason
            with error:
                try:
                    body = json.loads(error.read(8192))
                except (OSError, ValueError):
                    body = {}
            details = body.get("error") if isinstance(body, dict) else None
            if isinstance(details, dict) and isinstance(details.get("message"), str):
                message = details["message"].replace(self._api_key, "[redacted]")[:1000]
            raise RuntimeError(f"OpenRouter Decisions HTTP {error.code}: {message}") from None
        if not isinstance(result, dict) or not isinstance(result.get("answers"), dict):
            raise ValueError("OpenRouter returned an invalid Decisions response.")
        return result
