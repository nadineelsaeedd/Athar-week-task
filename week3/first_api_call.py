"""Week 3 assignment: my first API call.

Sends one system prompt and one user prompt to an OpenAI-compatible
chat-completion endpoint (here: Ollama on my computer), prints the answer,
the token counts and the estimated cost of the call.

Run:   python first_api_call.py               (uses MODEL below)
       python first_api_call.py llama3.1:8b   (try another model)
"""

import os   # read environment variables (where the key ends up after load_dotenv)
import sys  # read the optional model name from the command line, and exit cleanly

from dotenv import load_dotenv  # reads the .env file into environment variables
from openai import OpenAI       # the client class; Gemini accepts the same library

# ---------------------------------------------------------------------------
# Settings: the ONLY block to change when switching provider or model (Hint 4).
# ---------------------------------------------------------------------------
# Provider: Ollama, running on my own computer (fallback Option 2).
# I first tried the Gemini free tier, but Google returned 403 "free tier is not
# available for this project", so I switched provider by changing only this block.
# Ollama needs no real key; the client still requires some text, so I use "ollama".
KEY_NAME = None              # Gemini would be "GEMINI_API_KEY" (read from .env)
BASE_URL = "http://localhost:11434/v1/"
MODEL = "llama3.2"

# Prices in US dollars per 1 million tokens: (input, output).
# Local models cost $0. Source for the Gemini row: assignment price table,
# read from Google's pricing page on 24 Oct 2026.
PRICES = {
    "llama3.2": (0.0, 0.0),
    "llama3.1:8b": (0.0, 0.0),
    "gemini-3.1-flash-lite": (0.25, 1.50),
}
# For comparison: what the same tokens would cost on a paid cloud model.
COMPARE_MODEL = "gemini-3.1-flash-lite"

# My own content: a made-up, anonymised lab question (no real student data,
# as the Week 2 data rules require on the free tier).
SYSTEM_PROMPT = (
    "You are a teaching assistant for a first-year C++ programming lab. "
    "Give short, encouraging feedback. Point out the bug and the concept "
    "behind it, give one hint to fix it, but never write the corrected code."
)
USER_PROMPT = (
    "A student wants to print the numbers 1 to 10 and wrote:\n"
    "for (int i = 0; i <= 10; i++) { cout << i << endl; }\n"
    "Give feedback in at most four sentences."
)


def main():
    # 1. Load the key from .env. It is never typed into this file.
    load_dotenv()
    api_key = os.getenv(KEY_NAME) if KEY_NAME else "ollama"
    if not api_key:
        sys.exit(f"Error: {KEY_NAME} is missing. Add it to the .env file "
                 f"next to this script, e.g.  {KEY_NAME}=your-key-here")

    # A model name given on the command line overrides MODEL (for comparing).
    model = sys.argv[1] if len(sys.argv) > 1 else MODEL

    # 2. Create a client pointed at the provider.
    client = OpenAI(api_key=api_key, base_url=BASE_URL)

    # 3. Send one chat-completion request: model, system message, user message.
    response = client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": USER_PROMPT},
        ],
    )

    # 4. Print the answer: it sits in the first choice of the response (Hint 2).
    print(response.choices[0].message.content.strip())
    print()

    # 5. Token counts live in response.usage. Some models do not send them (Hint 3).
    usage = response.usage
    if usage is None or usage.prompt_tokens is None:
        print(f"Model:          {model}")
        print("This model did not return token counts, so the cost cannot be "
              "estimated. Try another model.")
        return

    input_tokens = usage.prompt_tokens        # tokens I sent (system + user prompt)
    output_tokens = usage.completion_tokens   # tokens the model wrote back
    total_tokens = usage.total_tokens

    print(f"Model:          {model}")
    print(f"Input tokens:   {input_tokens}")
    print(f"Output tokens:  {output_tokens}")
    print(f"Total tokens:   {total_tokens}")

    # Cost = (input tokens x input price + output tokens x output price) / 1,000,000
    if model not in PRICES:
        print(f"Estimated cost: unknown (add {model} to PRICES)")
        return
    input_price, output_price = PRICES[model]
    cost = (input_tokens * input_price + output_tokens * output_price) / 1_000_000
    print(f"Estimated cost: ${cost:.6f}  (about ${cost * 1000:.2f} per 1,000 calls)")

    # Same token counts priced on a paid cloud model, to compare.
    cmp_in, cmp_out = PRICES[COMPARE_MODEL]
    cmp_cost = (input_tokens * cmp_in + output_tokens * cmp_out) / 1_000_000
    print(f"Same tokens on {COMPARE_MODEL}: ${cmp_cost:.6f}  "
          f"(about ${cmp_cost * 1000:.3f} per 1,000 calls)")


if __name__ == "__main__":
    main()
