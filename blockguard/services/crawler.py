"""
BlockGuard Crawler Service.

A hardened web crawler for downloading suspected infringing files from URLs.
Implements timeout handling, HTTP error classification, and safe filename
extraction to ensure the scanner pipeline always receives valid input.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from urllib.parse import urlparse

import requests
from requests.exceptions import (
    ConnectionError as RequestsConnectionError,
    HTTPError,
    ReadTimeout,
    TooManyRedirects,
)

from config import get_config

_cfg = get_config()

# A realistic browser User-Agent to reduce bot-detection rejections.
_HEADERS = {
    "User-Agent": _cfg.CRAWLER_USER_AGENT,
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.5",
}

# Regex for stripping unsafe characters from derived filenames.
_SAFE_FILENAME_RE = re.compile(r"[^\w.\-]")


@dataclass
class CrawlerResult:
    """The result of a crawl attempt.

    Attributes:
        success:      True if the file was downloaded without error.
        file_bytes:   Raw bytes of the downloaded file (empty on failure).
        filename:     Derived filename for the downloaded content.
        log:          Human-readable status log shown in the UI console.
        error:        Error message string (populated only on failure).
    """
    success: bool
    file_bytes: bytes
    filename: str
    log: str
    error: str = ""


def _derive_filename(url: str) -> str:
    """Extract a safe filename from a URL path.

    Falls back to 'downloaded_file' if the URL path segment is empty
    or contains only query parameters.

    Args:
        url: The target URL string.

    Returns:
        A sanitised filename string.
    """
    parsed = urlparse(url)
    raw_name = parsed.path.rstrip("/").split("/")[-1].split("?")[0]
    safe = _SAFE_FILENAME_RE.sub("_", raw_name)
    return safe if safe else "downloaded_file"


def fetch_url(url: str) -> CrawlerResult:
    """Attempt to download a file from the given URL.

    Classifies failures with descriptive error messages so the UI can
    display meaningful feedback rather than raw exception traces.

    Args:
        url: Fully qualified URL of the suspected infringing resource.

    Returns:
        A CrawlerResult dataclass instance.
    """
    log = f"[CRAWLER] Initiating request → {url}\n"

    try:
        response = requests.get(
            url,
            headers=_HEADERS,
            timeout=_cfg.CRAWLER_TIMEOUT,
            allow_redirects=True,
            stream=False,
        )
        response.raise_for_status()

    except ReadTimeout:
        msg = f"Connection timed out after {_cfg.CRAWLER_TIMEOUT}s. The server may be slow or unreachable."
        return CrawlerResult(success=False, file_bytes=b"", filename="", log=log, error=msg)

    except HTTPError as exc:
        status = exc.response.status_code if exc.response else "unknown"
        msg = f"Server returned HTTP {status}. The resource may require authentication or be geo-blocked."
        return CrawlerResult(success=False, file_bytes=b"", filename="", log=log, error=msg)

    except RequestsConnectionError:
        msg = "Could not establish a connection. Check that the URL is reachable and the domain exists."
        return CrawlerResult(success=False, file_bytes=b"", filename="", log=log, error=msg)

    except TooManyRedirects:
        msg = "Too many redirects. The URL may point to a redirect loop."
        return CrawlerResult(success=False, file_bytes=b"", filename="", log=log, error=msg)

    except Exception as exc:  # pylint: disable=broad-except
        msg = f"Unexpected crawler error: {exc}"
        return CrawlerResult(success=False, file_bytes=b"", filename="", log=log, error=msg)

    filename = _derive_filename(url)
    content_type = response.headers.get("Content-Type", "")
    log += f"[CRAWLER] HTTP 200 OK — Content-Type: {content_type}\n"
    log += f"[CRAWLER] Downloaded {len(response.content):,} bytes as '{filename}'\n"

    return CrawlerResult(
        success=True,
        file_bytes=response.content,
        filename=filename,
        log=log,
    )
