from __future__ import annotations

import logging
import re

import httpx
from bs4 import BeautifulSoup
from tenacity import retry, retry_if_exception_type, stop_after_attempt, wait_exponential

from app.config import settings
from app.exceptions import FetchError

logger = logging.getLogger(__name__)

_UNWANTED_TAGS = ["script", "style", "nav", "footer", "aside", "header", "form", "noscript"]
_HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; ContentSummarizer/1.0; +https://github.com/summarizer)",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
    "Accept-Encoding": "gzip, deflate, br",
}


def _make_client() -> httpx.AsyncClient:
    return httpx.AsyncClient(
        http2=True,
        follow_redirects=True,
        max_redirects=5,
        timeout=httpx.Timeout(connect=5.0, read=settings.fetcher_timeout_seconds, write=5.0, pool=2.0),
        headers=_HEADERS,
        limits=httpx.Limits(max_connections=20, max_keepalive_connections=10),
    )


@retry(
    retry=retry_if_exception_type((httpx.TransportError, httpx.TimeoutException)),
    wait=wait_exponential(multiplier=1, min=1, max=8),
    stop=stop_after_attempt(3),
    reraise=True,
)
async def fetch_url_content(url: str) -> str:
    client = _make_client()
    try:
        async with client.stream("GET", url) as response:
            if response.status_code >= 400:
                raise FetchError(f"URL returned HTTP {response.status_code}: {url}")

            content_type = response.headers.get("content-type", "")
            if not any(t in content_type for t in ("text/html", "text/plain", "application/xhtml")):
                raise FetchError(f"Unsupported content-type '{content_type}' for URL: {url}")

            chunks: list[bytes] = []
            total = 0
            async for chunk in response.aiter_bytes(chunk_size=8192):
                total += len(chunk)
                if total > settings.fetcher_max_content_bytes:
                    logger.warning("url_fetch_truncated url=%s", url)
                    chunks.append(chunk[: settings.fetcher_max_content_bytes - (total - len(chunk))])
                    break
                chunks.append(chunk)

            raw_html = b"".join(chunks).decode("utf-8", errors="replace")

    except FetchError:
        raise
    except httpx.TimeoutException as exc:
        raise FetchError(f"Timeout fetching URL after {settings.fetcher_timeout_seconds}s: {url}") from exc
    except httpx.TooManyRedirects as exc:
        raise FetchError(f"Too many redirects for URL: {url}") from exc
    except httpx.RequestError as exc:
        raise FetchError(f"Network error fetching URL: {url} — {exc}") from exc
    finally:
        await client.aclose()

    return _extract_text(raw_html, url)


def _extract_text(html: str, url: str) -> str:
    soup = BeautifulSoup(html, "lxml")
    for tag in soup.find_all(_UNWANTED_TAGS):
        tag.decompose()
    body = soup.find("article") or soup.find("main") or soup.find("body") or soup
    text = body.get_text(separator="\n", strip=True)  # type: ignore[union-attr]
    text = re.sub(r"\n{3,}", "\n\n", text)
    if len(text) < 100:
        raise FetchError(f"Insufficient text content extracted from URL: {url}")
    return text[: settings.max_text_input_chars]
