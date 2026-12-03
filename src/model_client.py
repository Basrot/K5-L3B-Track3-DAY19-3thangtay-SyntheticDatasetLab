"""Minimal HTTP client for a chat-completions endpoint."""

from http.client import HTTPException
import json
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen


class ModelCallError(Exception):
    """A failed model call that the pipeline can record and skip."""

    def __init__(self, code, message):
        super().__init__(message)
        self.code = code


class ChatClient:
    def __init__(self, base_url, model, *, api_key=None, temperature=0.7, timeout=60):
        url = urlsplit(base_url)
        if url.scheme not in {"http", "https"} or not url.hostname:
            raise ValueError("LAB_MODEL_BASE_URL must be an HTTP(S) base URL.")
        if url.username or url.password or url.query or url.fragment:
            raise ValueError("Use LAB_MODEL_API_KEY for credentials and a plain base URL.")
        self.endpoint = base_url.rstrip("/") + "/chat/completions"
        self.model = model
        self.api_key = api_key
        self.temperature = temperature
        self.timeout = timeout

    def generate(self, prompt, *, json_schema=None):
        payload = {
            "model": self.model,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": self.temperature,
            "stream": False,
        }
        if json_schema is not None:
            payload["response_format"] = {
                "type": "json_schema",
                "json_schema": {"name": "timetable", "schema": json_schema},
            }
        body = json.dumps(payload).encode("utf-8")
        request = Request(self.endpoint, data=body, headers={"Content-Type": "application/json"})
        if self.api_key:
            request.add_unredirected_header("Authorization", f"Bearer {self.api_key}")
        try:
            with urlopen(request, timeout=self.timeout) as response:
                payload = response.read()
        except HTTPError as exc:
            exc.close()
            raise ModelCallError(f"HTTP_{exc.code}", f"Model endpoint returned HTTP {exc.code}.") from exc
        except URLError as exc:
            if isinstance(exc.reason, TimeoutError):
                raise ModelCallError("TIMEOUT", "Model request timed out.") from exc
            raise ModelCallError("NETWORK_ERROR", "Could not reach the model endpoint.") from exc
        except TimeoutError as exc:
            raise ModelCallError("TIMEOUT", "Model request timed out.") from exc
        except (OSError, HTTPException) as exc:
            raise ModelCallError("NETWORK_ERROR", "Connection to model endpoint failed.") from exc

        try:
            output = json.loads(payload)["choices"][0]["message"]["content"]
        except (ValueError, KeyError, IndexError, TypeError) as exc:
            raise ModelCallError("INVALID_RESPONSE", "Model endpoint returned an invalid response envelope.") from exc
        if not isinstance(output, str):
            raise ModelCallError("INVALID_RESPONSE", "Model response is missing text content.")
        return output
