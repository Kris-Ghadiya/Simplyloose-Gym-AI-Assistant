"""
LLM Provider — thin abstraction over ChatOpenAI.
Swap this module to change the underlying model without touching intent logic.
"""
from __future__ import annotations

import logging
from functools import lru_cache

from config import settings

logger = logging.getLogger(__name__)


@lru_cache(maxsize=1)
def get_llm():
    """Return a cached ChatOpenAI instance, or None if no API key is configured."""
    if not settings.openai_api_key or settings.openai_api_key.startswith("sk-..."):
        logger.warning("OPENAI_API_KEY not set — chatbot will use rule-based fallback.")
        return None
    try:
        from langchain_openai import ChatOpenAI
        return ChatOpenAI(
            model=settings.openai_model,
            temperature=0,
            api_key=settings.openai_api_key,
        )
    except Exception as exc:
        logger.error("Failed to initialise LLM: %s", exc)
        return None


def llm_available() -> bool:
    return get_llm() is not None
