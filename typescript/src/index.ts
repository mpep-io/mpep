/**
 * @mpep/client — a tiny, dependency-free client for the mpep.io API.
 *
 * The USPTO Manual of Patent Examining Procedure as structured, citable data
 * for LLM agents. Get a free API key at https://mpep.io/keys
 *
 * ```ts
 * import { MPEP } from "@mpep/client";
 * const mpep = new MPEP(); // reads MPEP_API_KEY
 * const { results } = await mpep.search("motivation to combine");
 * console.log(results[0].section);
 * ```
 */

export const DEFAULT_BASE_URL = "https://api.mpep.io";
const KEYS_URL = "https://mpep.io/keys";

export class MpepError extends Error {}
export class AuthError extends MpepError {}
export class RateLimitError extends MpepError {}
export class NotFoundError extends MpepError {}

export interface ClientOptions {
  /** Your API key. Falls back to process.env.MPEP_API_KEY. */
  apiKey?: string;
  /** Override the API host (default https://api.mpep.io). */
  baseUrl?: string;
  /** Per-request timeout in ms (default 30000). */
  timeoutMs?: number;
  /** Retries on HTTP 429, honoring Retry-After (default 3). */
  maxRetries?: number;
}

export interface SearchResult {
  section: string;
  where: string;
  quality: "structured" | "raw";
  snippet: string;
}

const sleep = (ms: number) => new Promise((r) => setTimeout(r, ms));

export class MPEP {
  private apiKey: string;
  private baseUrl: string;
  private timeoutMs: number;
  private maxRetries: number;

  constructor(opts: ClientOptions = {}) {
    const envKey =
      typeof process !== "undefined" ? process.env?.MPEP_API_KEY : undefined;
    this.apiKey = opts.apiKey ?? envKey ?? "";
    if (!this.apiKey) {
      throw new AuthError(
        `No API key. Pass { apiKey } or set MPEP_API_KEY. Free key: ${KEYS_URL}`,
      );
    }
    this.baseUrl = (opts.baseUrl ?? DEFAULT_BASE_URL).replace(/\/+$/, "");
    this.timeoutMs = opts.timeoutMs ?? 30_000;
    this.maxRetries = opts.maxRetries ?? 3;
  }

  private async get<T = any>(
    path: string,
    params?: Record<string, string | number | undefined>,
  ): Promise<T> {
    const url = new URL(this.baseUrl + path);
    for (const [k, v] of Object.entries(params ?? {})) {
      if (v !== undefined) url.searchParams.set(k, String(v));
    }
    for (let attempt = 0; ; attempt++) {
      const ctrl = new AbortController();
      const timer = setTimeout(() => ctrl.abort(), this.timeoutMs);
      let res: Response;
      try {
        res = await fetch(url, {
          headers: {
            Authorization: `Bearer ${this.apiKey}`,
            Accept: "application/json",
          },
          signal: ctrl.signal,
        });
      } catch (e) {
        clearTimeout(timer);
        throw new MpepError(`connection error: ${(e as Error).message}`);
      }
      clearTimeout(timer);

      if (res.ok) return (await res.json()) as T;
      if (res.status === 401)
        throw new AuthError(`Invalid or missing API key. Get one at ${KEYS_URL}`);
      if (res.status === 404) throw new NotFoundError(url.toString());
      if (res.status === 429 && attempt < this.maxRetries) {
        const ra = Number(res.headers.get("Retry-After"));
        await sleep(Math.min((Number.isFinite(ra) ? ra : 2 ** attempt) * 1000, 60_000));
        continue;
      }
      if (res.status === 429)
        throw new RateLimitError("rate limit exceeded; retries exhausted");
      throw new MpepError(`HTTP ${res.status}: ${(await res.text()).slice(0, 300)}`);
    }
  }

  /** Full-text search across all sections (BM25). scope: "all" | "structured". */
  search(
    q: string,
    opts: { scope?: string; limit?: number } = {},
  ): Promise<{ results: SearchResult[]; query: string }> {
    return this.get("/v1/search", { q, scope: opts.scope ?? "all", limit: opts.limit ?? 10 });
  }

  /** Full text of an MPEP section (e.g. "2143", "2143.01(a)"). Paginated. */
  getSection(number: string, part = 1): Promise<any> {
    return this.get(`/v1/sections/${encodeURIComponent(number)}`, { part });
  }

  /** Resolve a citation ("35 U.S.C. 103", "37 CFR 1.111", "KSR", "550 U.S. 398"). */
  resolveCitation(q: string): Promise<any> {
    return this.get("/v1/citations/resolve", { q });
  }

  /** Reverse lookup: every MPEP section that cites an authority. */
  whatCites(authority: string, limit = 25): Promise<any> {
    return this.get("/v1/what-cites", { authority, limit });
  }

  /** Full opinion text for a cited case (paginated). */
  readCase(caseRef: string, part = 1): Promise<any> {
    return this.get(`/v1/cases/${encodeURIComponent(caseRef)}/opinion`, { part });
  }

  /** Examiner form paragraph text by number (e.g. "7.30.01"). */
  getFormParagraph(number: string): Promise<any> {
    return this.get(`/v1/form-paragraphs/${encodeURIComponent(number)}`);
  }

  /** Corpus edition/revision and structured-vs-raw coverage by chapter. */
  coverage(): Promise<any> {
    return this.get("/v1/coverage");
  }

  /** Fetch every page of a section and return the joined markdown. */
  sectionText(number: string): Promise<string> {
    return joinParts((p) => this.getSection(number, p));
  }

  /** Fetch every page of an opinion and return the joined text. */
  caseText(caseRef: string): Promise<string> {
    return joinParts((p) => this.readCase(caseRef, p));
  }
}

async function joinParts(fetchPart: (p: number) => Promise<any>): Promise<string> {
  const first = await fetchPart(1);
  const total = Number(first.total_parts ?? 1) || 1;
  const parts = [first.text ?? ""];
  for (let p = 2; p <= total; p++) parts.push((await fetchPart(p)).text ?? "");
  return parts.filter(Boolean).join("\n");
}
