"""Chat calls to OpenAI-compatible endpoints. A model id is "<provider>:<model name>"."""
import json
import os
import re
import time
import urllib.error
import urllib.request

from acl_ms3 import config  # noqa: F401  (loads .env)

# provider -> (base URL, environment variable holding the key; None = no key needed)
PROVIDERS = {
    "groq": ("https://api.groq.com/openai/v1", "GROQ_API_KEY"),
    "openrouter": ("https://openrouter.ai/api/v1", "OPENROUTER_API_KEY"),
    "ollama": ("http://localhost:11434/v1", None),
}
TIMEOUT_S = float(os.getenv("LLM_TIMEOUT_S", "60"))


class ApiError(Exception):
    """Any failure to get an answer. Details are deliberately not carried to the interface."""


def available_models() -> list[str]:
    return [m.strip() for m in os.getenv("LLM_MODELS", "").split(",") if m.strip()]


def chat(model_id: str, messages: list[dict]) -> dict:
    """Returns {"text", "latency_s", "input_tokens", "output_tokens"} or raises ApiError."""
    try:
        provider, _, name = model_id.partition(":")
        base, key_variable = PROVIDERS[provider]
        headers = {"Content-Type": "application/json", "User-Agent": "acl-ms3"}
        if key_variable:
            key = os.getenv(key_variable)
            if not key:
                raise ApiError("missing key")
            headers["Authorization"] = f"Bearer {key}"
        body = json.dumps({"model": name, "messages": messages, "temperature": 0}).encode()
        request = urllib.request.Request(f"{base}/chat/completions", data=body, headers=headers)
        started = time.perf_counter()
        with urllib.request.urlopen(request, timeout=TIMEOUT_S) as response:
            payload = json.load(response)
        latency = time.perf_counter() - started
        # some reasoning models put their thinking inside the answer; keep only the answer
        text = re.sub(r"<think>.*?</think>", "", payload["choices"][0]["message"]["content"],
                      flags=re.DOTALL).strip()
        if "<think>" in text:
            raise ApiError("unfinished answer")
        if not text:
            raise ApiError("empty answer")
        usage = payload.get("usage") or {}
        return {"text": text, "latency_s": round(latency, 3),
                "input_tokens": usage.get("prompt_tokens"),
                "output_tokens": usage.get("completion_tokens")}
    except ApiError:
        raise
    except urllib.error.HTTPError as error:   # the status code helps check_models.py
        raise ApiError(f"HTTP {error.code}") from None
    except Exception as error:  # network, HTTP status, bad JSON, unknown provider
        raise ApiError(type(error).__name__) from None
