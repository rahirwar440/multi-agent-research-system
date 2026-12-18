"""
Single shared LLM client (Groq) used by all agents.
Keeping it in one place makes it easy to swap providers later (e.g. OpenAI).
"""
import time
from groq import Groq, RateLimitError
from app.config import settings

_client = Groq(api_key=settings.GROQ_API_KEY)

# Groq's free tier has a tokens-per-minute (TPM) cap. When several agents
# call the LLM back to back, we can briefly exceed it (HTTP 429). Instead of
# failing the whole run, wait for the rate-limit window to recover and retry.
_RETRY_WAITS = [5, 10, 20, 30]  # seconds to wait before each retry


def call_llm(system_prompt: str, user_prompt: str, temperature: float = 0.4) -> str:
    """
    Synchronous call to Groq's chat completion endpoint, with automatic
    retry on rate-limit errors. Returns the assistant's text response.
    """
    for attempt in range(len(_RETRY_WAITS) + 1):
        try:
            response = _client.chat.completions.create(
                model=settings.GROQ_MODEL,
                temperature=temperature,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
            )
            return response.choices[0].message.content
        except RateLimitError:
            if attempt == len(_RETRY_WAITS):
                raise  # out of retries, surface the error
            time.sleep(_RETRY_WAITS[attempt])
