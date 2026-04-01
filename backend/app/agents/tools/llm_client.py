"""
LLM factory. Swap GROQ → OpenAI by changing one env var.
"""
import json
import re
from functools import lru_cache

from langchain_groq import ChatGroq
from langchain_core.messages import HumanMessage, SystemMessage
from tenacity import retry, stop_after_attempt, wait_exponential

from app.core.config import settings
from app.core.logging import logger


@lru_cache(maxsize=1)
def get_llm() -> ChatGroq:
    return ChatGroq(
        api_key=settings.GROQ_API_KEY,
        model=settings.GROQ_MODEL,
        temperature=0.1,
        max_tokens=2048,
    )


@retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=10))
def llm_call(system_prompt: str, user_prompt: str) -> str:
    """Make a chat completion call and return the raw string response."""
    llm = get_llm()
    messages = [
        SystemMessage(content=system_prompt),
        HumanMessage(content=user_prompt),
    ]
    response = llm.invoke(messages)
    return response.content


def llm_call_json(system_prompt: str, user_prompt: str) -> dict:
    """Make an LLM call and parse the response as JSON."""
    raw = llm_call(system_prompt, user_prompt)

    # Strip markdown code fences if present
    cleaned = re.sub(r"```(?:json)?", "", raw).strip().rstrip("```").strip()

    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        # Attempt to find JSON object within the response
        match = re.search(r"\{.*\}", cleaned, re.DOTALL)
        if match:
            return json.loads(match.group())
        logger.error("llm_json_parse_failed", raw=raw[:300])
        raise ValueError(f"LLM returned non-JSON: {raw[:200]}")
