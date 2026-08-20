"""
Single shared LLM client (Groq) used by all agents.
Keeping it in one place makes it easy to swap providers later (e.g. OpenAI).
"""
from groq import Groq
from app.config import settings

_client = Groq(api_key=settings.GROQ_API_KEY)


def call_llm(system_prompt: str, user_prompt: str, temperature: float = 0.4) -> str:
    """
    Simple synchronous call to Groq's chat completion endpoint.
    Returns the assistant's text response.
    """
    response = _client.chat.completions.create(
        model=settings.GROQ_MODEL,
        temperature=temperature,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
    )
    return response.choices[0].message.content
