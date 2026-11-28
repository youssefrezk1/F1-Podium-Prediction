"""Call every model in LLM_MODELS once with a real grounded prompt. Never prints keys.

    uv run python scripts/check_models.py
"""
import os
import sys

from acl_ms3.llm import prompts, providers
from acl_ms3.retrieval.templates import TEMPLATES

HINTS = {
    "missing key": "add the key to .env in this project folder",
    "HTTP 401": "the key was rejected",
    "HTTP 403": "access refused for this key or network",
    "HTTP 404": "this model id is not available to your account",
    "HTTP 429": "rate limit reached; wait a minute",
}
# A fixed, real result (2019 German GP podium) so every model gets the same input.
ROWS = [{"Finishing_Order": 1, "Driver": "Max Verstappen", "Constructor": "Red Bull", "Grid": 2},
        {"Finishing_Order": 2, "Driver": "Sebastian Vettel", "Constructor": "Ferrari", "Grid": 20},
        {"Finishing_Order": 3, "Driver": "Daniil Kvyat", "Constructor": "Toro Rosso", "Grid": 14}]


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    models = providers.available_models()
    if not models:
        print("LLM_MODELS is empty. See .env.example.")
        return 1
    if any(m.startswith("groq:") for m in models) and not os.getenv("GROQ_API_KEY"):
        print("GROQ_API_KEY is empty: paste your key after 'GROQ_API_KEY=' in .env and save.")
        return 1
    messages = prompts.build("Who was on the podium at the 2019 German Grand Prix?", "race_result",
                             {"race_id": {"label": "2019 German Grand Prix"}}, ROWS,
                             TEMPLATES["T_race_classification"].scope)
    failed = 0
    for model in models:
        try:
            answer = providers.chat(model, messages)
        except providers.ApiError as error:
            failed += 1
            print(f"\nFAILED {model}: {error}  {HINTS.get(str(error), '')}")
            continue
        print(f"\nOK {model}  {answer['latency_s']} s, {answer['input_tokens']} tokens in, "
              f"{answer['output_tokens']} out\n{answer['text']}")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
