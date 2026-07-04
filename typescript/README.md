# @mpep/client

Dependency-free TypeScript/JavaScript client for the [mpep.io](https://mpep.io)
API — the USPTO Manual of Patent Examining Procedure as structured, citable
data.

**[Get a free API key →](https://mpep.io/keys)**

```bash
npm install @mpep/client
```

```ts
import { MPEP } from "@mpep/client";

const mpep = new MPEP({ apiKey: process.env.MPEP_API_KEY });

// search the manual
const { results } = await mpep.search("motivation to combine", { limit: 3 });

// resolve a citation — statutes return full text, cases return a holding
const statute = await mpep.resolveCitation("35 U.S.C. 103");
const ksr = await mpep.resolveCitation("KSR");

// reverse citations, and full section / opinion text (pagination handled)
await mpep.whatCites("KSR");
await mpep.sectionText("2143");
await mpep.caseText("KSR");
```

Zero runtime dependencies — uses the built-in `fetch` (Node 18+, browsers,
Deno, Bun, edge runtimes). Fully typed. Handles auth, 429 retries, and
pagination. Errors: `AuthError`, `RateLimitError`, `NotFoundError`,
`MpepError`.

Docs: [api.mpep.io/docs](https://api.mpep.io/docs) · MIT licensed.
