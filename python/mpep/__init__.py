"""mpep — a tiny, dependency-free client for the mpep.io API.

The USPTO Manual of Patent Examining Procedure as structured, citable data:
sections, statutes, rules, cases (with AI holdings and full opinions), and
the citation graph between them — grounded in a pinned, hash-verified corpus.

Get a free API key at https://mpep.io/keys

    from mpep import Client
    mpep = Client()  # reads MPEP_API_KEY
    print(mpep.search("motivation to combine")["results"][0]["section"])
"""

from .client import (
    Client,
    MpepError,
    AuthError,
    RateLimitError,
    NotFoundError,
)

__all__ = [
    "Client",
    "MpepError",
    "AuthError",
    "RateLimitError",
    "NotFoundError",
]
__version__ = "0.1.0"
