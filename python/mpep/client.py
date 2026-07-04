"""Dependency-free client for api.mpep.io (Python 3.8+, stdlib only)."""

from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request
from typing import Any

DEFAULT_BASE_URL = "https://api.mpep.io"
_KEYS_URL = "https://mpep.io/keys"


class MpepError(Exception):
    """Base error for all client failures."""


class AuthError(MpepError):
    """Missing or invalid API key (HTTP 401)."""


class RateLimitError(MpepError):
    """Rate limit exceeded and retries exhausted (HTTP 429)."""


class NotFoundError(MpepError):
    """The requested section / case / citation was not found (HTTP 404)."""


class Client:
    """A thin client over the mpep.io REST API.

    Args:
        api_key: your key. Falls back to the ``MPEP_API_KEY`` env var.
        base_url: override the API host (default ``https://api.mpep.io``).
        timeout: per-request timeout in seconds.
        max_retries: retries on HTTP 429, honoring ``Retry-After``.
    """

    def __init__(
        self,
        api_key: str | None = None,
        base_url: str = DEFAULT_BASE_URL,
        timeout: float = 30.0,
        max_retries: int = 3,
    ) -> None:
        self.api_key = api_key or os.environ.get("MPEP_API_KEY")
        if not self.api_key:
            raise AuthError(
                "No API key. Pass api_key=... or set the MPEP_API_KEY "
                f"environment variable. Get a free key at {_KEYS_URL}"
            )
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.max_retries = max_retries

    # ------------------------------------------------------------------ http
    def _get(self, path: str, params: dict[str, Any] | None = None) -> dict:
        query = ""
        if params:
            clean = {k: v for k, v in params.items() if v is not None}
            query = "?" + urllib.parse.urlencode(clean)
        url = f"{self.base_url}{path}{query}"
        req = urllib.request.Request(
            url,
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Accept": "application/json",
                "User-Agent": f"mpep-python/{_version()}",
            },
        )
        attempt = 0
        while True:
            try:
                with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                    return json.loads(resp.read().decode("utf-8"))
            except urllib.error.HTTPError as e:
                if e.code == 401:
                    raise AuthError(
                        f"Invalid or missing API key. Get one at {_KEYS_URL}"
                    ) from None
                if e.code == 404:
                    raise NotFoundError(url) from None
                if e.code == 429 and attempt < self.max_retries:
                    retry_after = e.headers.get("Retry-After")
                    wait = int(retry_after) if (retry_after or "").isdigit() else 2**attempt
                    time.sleep(min(wait, 60))
                    attempt += 1
                    continue
                if e.code == 429:
                    raise RateLimitError(
                        "rate limit exceeded; retries exhausted"
                    ) from None
                body = e.read().decode("utf-8", "replace")[:300]
                raise MpepError(f"HTTP {e.code}: {body}") from None
            except urllib.error.URLError as e:
                raise MpepError(f"connection error: {e.reason}") from None

    # --------------------------------------------------------------- endpoints
    def search(self, q: str, scope: str = "all", limit: int = 10) -> dict:
        """Full-text search across all sections (BM25).

        ``scope`` is ``"all"`` or ``"structured"``. Returns ``{results: [...]}``
        where each result has ``section``, ``where``, ``quality``, ``snippet``.
        """
        return self._get("/v1/search", {"q": q, "scope": scope, "limit": limit})

    def get_section(self, number: str, part: int = 1) -> dict:
        """Full text of an MPEP section (e.g. ``"2143"``, ``"2143.01(a)"``).

        Long sections paginate; the response carries ``part`` / ``total_parts``.
        Use :meth:`section_text` to get the whole thing joined.
        """
        return self._get(f"/v1/sections/{urllib.parse.quote(number)}", {"part": part})

    def resolve_citation(self, q: str) -> dict:
        """Resolve a citation to its target and where the MPEP discusses it.

        Accepts ``"MPEP 2143.01"``, ``"35 U.S.C. 103"``, ``"37 CFR 1.111"``,
        a case name like ``"KSR"``, or a reporter cite like ``"550 U.S. 398"``.
        Statute results include the full provision text; case results include
        an AI holding summary.
        """
        return self._get("/v1/citations/resolve", {"q": q})

    def what_cites(self, authority: str, limit: int = 25) -> dict:
        """Reverse lookup: every MPEP section that cites an authority."""
        return self._get("/v1/what-cites", {"authority": authority, "limit": limit})

    def read_case(self, case: str, part: int = 1) -> dict:
        """Full opinion text for a cited case (paginated).

        ``case`` is a short name (``"KSR"``) or reporter cite (``"550 U.S. 398"``).
        Use :meth:`case_text` to get the whole opinion joined.
        """
        return self._get(
            f"/v1/cases/{urllib.parse.quote(case)}/opinion", {"part": part}
        )

    def get_form_paragraph(self, number: str) -> dict:
        """Examiner form paragraph text by number (e.g. ``"7.30.01"``)."""
        return self._get(f"/v1/form-paragraphs/{urllib.parse.quote(number)}")

    def coverage(self) -> dict:
        """Corpus edition/revision and structured-vs-raw coverage by chapter."""
        return self._get("/v1/coverage")

    # ----------------------------------------------------------- convenience
    def section_text(self, number: str) -> str:
        """Fetch every page of a section and return the joined markdown."""
        return self._join_parts(lambda p: self.get_section(number, part=p))

    def case_text(self, case: str) -> str:
        """Fetch every page of an opinion and return the joined text."""
        return self._join_parts(lambda p: self.read_case(case, part=p))

    @staticmethod
    def _join_parts(fetch) -> str:
        first = fetch(1)
        total = int(first.get("total_parts", 1) or 1)
        parts = [first.get("text", "")]
        for p in range(2, total + 1):
            parts.append(fetch(p).get("text", ""))
        return "\n".join(x for x in parts if x)


def _version() -> str:
    try:
        from . import __version__

        return __version__
    except Exception:
        return "0"
