from __future__ import annotations

import logging

from openai import AsyncOpenAI, APIConnectionError, APIStatusError, RateLimitError
from tenacity import retry, retry_if_exception_type, stop_after_attempt, wait_exponential

from app.config import settings
from app.exceptions import LLMError

logger = logging.getLogger(__name__)

_DEFAULT_SYSTEM_PROMPT = (
    "You are an expert summarisation assistant. "
    "Given the following article or document, produce a clear, concise, and accurate summary "
    "that captures the key points, main arguments, and important conclusions. "
    "Write in plain English. Use paragraphs — no bullet lists. "
    "Aim for 3–5 sentences unless the content is very long, in which case up to 10 sentences is acceptable."
)


def _get_llm_client() -> AsyncOpenAI:
    if settings.llm_provider == "ollama":
        return AsyncOpenAI(
            api_key="ollama",
            base_url=settings.ollama_base_url,
            timeout=settings.llm_request_timeout_seconds,
            max_retries=0,
        )
    return AsyncOpenAI(
        api_key=settings.openai_api_key,
        timeout=settings.llm_request_timeout_seconds,
        max_retries=0,
    )


def _active_model() -> str:
    return settings.ollama_model if settings.llm_provider == "ollama" else settings.openai_model


@retry(
    retry=retry_if_exception_type((RateLimitError, APIConnectionError)),
    wait=wait_exponential(multiplier=2, min=2, max=30),
    stop=stop_after_attempt(4),
    reraise=True,
)
async def generate_summary(content: str, system_prompt: str | None = None) -> str:
    client = _get_llm_client()
    model = _active_model()
    safe_content = content[: settings.max_text_input_chars]
    prompt = system_prompt or _DEFAULT_SYSTEM_PROMPT

    try:
        response = await client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": prompt},
                {"role": "user", "content": safe_content},
            ],
            max_tokens=settings.openai_max_tokens,
            temperature=settings.openai_temperature,
        )
    except RateLimitError as exc:
        logger.error("llm_rate_limit model=%s", model)
        raise LLMError("LLM rate limit reached — please retry shortly.") from exc
    except APIConnectionError as exc:
        logger.error("llm_connection_error model=%s", model)
        raise LLMError("Cannot reach the LLM API — network error.") from exc
    except APIStatusError as exc:
        logger.error("llm_api_error status=%d model=%s", exc.status_code, model)
        raise LLMError(f"LLM API error (HTTP {exc.status_code}).") from exc

    summary = (response.choices[0].message.content or "").strip()
    if not summary:
        raise LLMError("LLM returned an empty summary.")

    logger.info("llm_summary_generated model=%s tokens=%d", model, response.usage.total_tokens if response.usage else 0)
    return summary
