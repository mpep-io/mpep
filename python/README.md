# mpep

Dependency-free Python client for the [mpep.io](https://mpep.io) API — the
USPTO Manual of Patent Examining Procedure as structured, citable data.

**[Get a free API key →](https://mpep.io/keys)**

```bash
pip install mpep
export MPEP_API_KEY=...
```

```python
from mpep import Client

mpep = Client()  # reads MPEP_API_KEY

# search the manual
for hit in mpep.search("motivation to combine", limit=3)["results"]:
    print(hit["section"], hit["where"])

# resolve a citation — statutes return full text, cases return a holding
print(mpep.resolve_citation("35 U.S.C. 103")["text"])
print(mpep.resolve_citation("KSR")["holding"])

# reverse citations: which sections cite a case?
mpep.what_cites("KSR")

# full section / opinion text (pagination handled for you)
print(mpep.section_text("2143"))
print(mpep.case_text("KSR"))
```

Zero dependencies (stdlib only), Python 3.8+. Handles auth, 429 retries with
`Retry-After`, and pagination. Errors: `AuthError`, `RateLimitError`,
`NotFoundError`, `MpepError`.

Docs: [api.mpep.io/docs](https://api.mpep.io/docs) · MIT licensed.
