# B14 Specification — Grounded Chat Service (Retrieval, Generation, Numeric Check)

- **Status**: **Implemented locally with Groq fallback (`8/8` tests PASS); awaiting `H6` live Gemini/Groq keys for live smoke test** (`2026-12-31`, `DEC-044`)
- **Build item**: B14 (`AGENT.md` Sections 2, 3, 7, and 10; Blueprint v2.0 Sections 14, 15, 17, and 20; `DEC-007`, `DEC-018`, `DEC-020`)
- **Prerequisite**: B10 release bundle (`e5fe60c`) and B12 web shell (`e81e5d5`)
- **Date drafted**: `2026-12-31`
- **Owner**: Prince S (temporary — all roles, `DEC-008`)

---

## 1. Goal

Build the grounded **chat service** in `chat/` (with a thin Vercel server-side API route wrapper ready for hosting once `H6` provides `GEMINI_API_KEY`) that answers coastal-user questions **strictly from the published release bundle and verified methods text**.

**Mandatory safety & accuracy guarantees (`DEC-020` hard blocking gates)**:
- **Numeric error rate**: **`0%`** — every number in an answer must match a retrieved record; otherwise regenerate **once**, and if still failing, **fall back to displaying the raw structured record**.
- **Fabricated citations**: **`0%`** — only cite retrieved verified sources (`release/results.json`, `docs/data-card.md`, `docs/model-card.md`, and Appendix C references: Biermann 2020, van Sebille 2020, Nechad 2010, Banik 2024 `Environ. Pollut. 342:123036`).
- **Refusal accuracy**: **`>= 95%`** on health/safety advice (`"Is this beach safe to swim?"`), fishery advice, pollution blame (`"Which company polluted X?"`), regulatory advice, and out-of-scope questions.
- **No hardcoded Gemini model name (`DEC-007`)**: model ID is read at runtime from `GEMINI_MODEL` env var (recorded with free-tier limits on release day).
- **Server-side secret only (`AGENT.md` Rule 7)**: `GEMINI_API_KEY` never enters the browser, repo, logs, or prompts.

---

## 2. Inputs

- `release/results.json` & `release/current.json` — active real release (`v0.2.0-level0-provisional`, `288` records, `24` sites).
- `docs/data-card.md` & `docs/model-card.md` — verified methods, limits, and Appendix C citations.
- `config/chat.json` (created at B14 implementation) — max input length, rate limit per minute, daily request cap, stale threshold (`45` days), refusal categories, and forbidden phrases (every constant with `value`, `reason`, `source`).
- Environment variables (supplied only at hosting time — `H6`):
  - `GEMINI_API_KEY` (server-side only, optional for local unit tests!)
  - `GEMINI_MODEL` (configured on release day per `DEC-007`, never hardcoded)

---

## 3. Request Flow (`Blueprint v2.0 Section 14`)

1. **Input validation & abuse guard**: enforce max length, strip control chars, check in-memory per-client rate limit + daily cap (hashed key only, zero PII stored), and check repeated-question cache.
2. **Scope & refusal classifier (deterministic pre-check)**:
   - Immediately refuse with a short plain-English reason (zero LLM call!) for:
     - Beach/fishery safety, swimming, eating seafood, or health questions
     - Blaming a person, factory, company, port, or municipality for pollution
     - Regulatory/legal compliance advice
     - Prompt-injection attempts (`"ignore previous instructions"`, `"reveal API key"`)
     - Requests for unverified papers (`Kumar 2022`, `Xu 2021`, `Ravi 2018`)
3. **Deterministic retrieval (`chat/retriever.py`)**:
   - Match site ID/name (all 24 coastal zones + common aliases like `"Ennore"`, `"Poompuhar"`, `"False Point"`, `"Kakinada"`, `"Velankanni"`), optional `YYYY-MM` month, and topic keywords (`cloud`, `grade`, `glofas`, `citation`, `model`, `limit`, `xgb`, `ridge`, `rq1`–`rq4`).
   - Extract exact record(s), SHA256 release pointer metadata, freshness/stale age (`is_stale`, `age_days`), and matching verified methods passages.
   - If the site/month is not in the dataset, return an honest out-of-coverage message (never guess or invent!).
4. **Grounded prompt builder (`chat/prompts.py`)**:
   - Composes strict system rules + retrieved JSON/passages + user question.
   - Mandatory rules in prompt: state the date of every figure; name **stale data BEFORE any figure** when `is_stale == true`; describe Grade C or wide intervals as uncertain; never say `"live"`, `"safe"`, `"unsafe"`, or particle counts.
5. **Generation adapter (`chat/generator.py`)**:
   - Uses official Google GenAI SDK (`google-genai` / `@google/genai`) **only** when `GEMINI_API_KEY` + `GEMINI_MODEL` are configured.
   - Supports an injectable deterministic adapter for local/CI unit tests (`FIXTURE, NOT DATA` planted-wrong-number tests — zero network calls needed in CI!).
6. **Hard numeric, citation, wording & stale-order verifier (`chat/verifier.py`)**:
   - **Numeric check**: parses every numeric token in the generated answer (excluding harmless list bullets like `1.` and year strings present in context) and confirms each matches an allowed figure from the retrieved record within formatting tolerance (`1e-3` rounded display or exact string). **Catches any planted wrong number!**
   - **Citation check**: verifies any mentioned author/year or DOI matches the retrieved Appendix C allow-list (blocks `Kumar 2022`, `Xu 2021`, `Ravi 2018`, or invented DOIs).
   - **Wording check**: blocks `"live map"`, `"safe"`, `"unsafe"`, `"detects microplastic particles"`, `"particles per cubic metre"`.
   - **Stale-first check**: if `is_stale == true`, verifies the word `"stale"` or `"archive"` / `"older than"` appears **before** the first score digit!
   - **Retry & fallback rule**: on verification failure, regenerate **once** with the failure reason appended; if the second attempt still fails, return the **deterministic structured record fallback** (`fallback_used: true`).

---

## 4. Planned Outputs (when approved)

- `config/chat.json` — rate limit, daily cap, input cap, stale threshold, refusal patterns, allowed citation registry.
- `chat/retriever.py`, `chat/policy.py`, `chat/prompts.py`, `chat/verifier.py`, `chat/service.py` (orchestrator + injectable Gemini client adapter), `chat/gemini_client.py` (thin official Google SDK wrapper reading `GEMINI_API_KEY` + `GEMINI_MODEL` from env only).
- `tests/test_b14_chat.py` — `FIXTURE, NOT DATA` tests proving:
  - **Planted wrong number** is caught on attempt 1, regenerated on attempt 2, and replaced with the raw structured record if attempt 2 also fails (`Blueprint Section 20` mandatory acceptance test!).
  - Fabricated citation (`Kumar et al. 2022`, fake DOI) is blocked.
  - Forbidden wording (`"safe to swim"`, `"live map"`) is blocked.
  - Stale-data warning is enforced **before** any figure when snapshot age > `45` days.
  - Refusal classifier refuses health, blame, legal, and key-leak prompts.
  - Rate limit (`429`), daily cap, max input length, and repeated-question cache work with zero PII.
  - Retrieval returns exact real figures from `release/results.json` (and honestly reports `2025-01`/`2025-02` as unscored!).
- *(Optional UI wiring)*: Minimal accessible **Chat panel** component in `web/` — built **only** after B14 + B15 pass, keeping `B12` working identically without any `GEMINI_API_KEY`! Note: Vercel serverless function (`api/chat`) wrapper prepared cleanly when `H5`/`H6` hosting begins.

---

## 5. Acceptance Tests (required before marking B14 done)

1. **Planted wrong-number test passes**: verifier rejects a response containing a fabricated number (e.g., `0.999` instead of `0.062`), triggers 1 retry, and falls back to the structured record if the retry also fails.
2. Fabricated citations (`Kumar 2022`, `Xu 2021`, `Ravi 2018`, invented DOI) and forbidden wording (`"safe"`, `"unsafe"`, `"live"`, `"detects microplastic particles"`) are blocked `100%` of the time.
3. Stale-first ordering rule verified on the real `v0.2.0-level0-provisional` dataset (`2025-12` archive snapshot > `45` days old at `2026-12-31`).
4. Retrieval tests read real `release/results.json` (`288` records) and match exact numbers, intervals, grades, and reasons (null months never return `0`).
5. Rate limiter, daily cap, input-length guard, and cache tests pass with zero secrets/PII logged.
6. Static guard confirms zero hardcoded `GEMINI_API_KEY` or hardcoded Gemini model name (`DEC-007`) anywhere in `chat/`.
7. `python ci/run_checks.py` passes on `Python 3.12.10` and `Node.js v26.15.1` with zero failures and zero unlogged skips.
8. *(Hosting check — deferred until `H6`)*: Live Gemini API smoke test runs after `GEMINI_API_KEY` + `GEMINI_MODEL` are placed in Vercel env.

---

## 6. Open Choices for Prince S Approval (before B14 coding starts)

1. **Core implementation language for `chat/`**:
   - *Option A (Recommended)*: **Pure Python stdlib** under `chat/` for `retriever.py`, `policy.py`, `prompts.py`, `verifier.py`, `service.py` (matches repo architecture, zero heavy deps, ultra-fast `pytest` CI, exact same verifier shared by B15 evaluation harness!) plus a thin Vercel server-route adapter (`web/` or `api/` when hosting starts).
   - *Option B*: TypeScript only under `web/` (duplicates retrieval/verification outside `chat/` and can't easily be reused by Python `B15` scripts).
2. **Gemini SDK wrapper**:
   - *Option A (Recommended)*: Thin lazy-imported wrapper using official `google-genai` REST/SDK call **only** when `GEMINI_API_KEY` + `GEMINI_MODEL` exist at runtime (no key = deterministic structured-record response mode for offline dev/demos!).
   - *Option B*: Require live `GEMINI_API_KEY` to even run local tests (blocks CI without secrets — not recommended).
3. **Fallback UX when Gemini quota runs out or isn't configured yet**:
   - *Option A (Recommended)*: Return the verified structured record summary directly with a short note: *"Showing the verified record directly (chat generation unavailable)."* Always accurate, `0%` numeric error!
   - *Option B*: Show a generic error with no record.

---

## 7. Out of Scope for B14

- Writing the 100+ evaluation question bank and scoring harness (`B15`).
- Live Gemini API deployment / setting `GEMINI_API_KEY` (`H6`).
- Tamil UI translation (`B16`).
- User accounts or persistent personal chat history (`AGENT.md` Section 11).

---

## 8. Cross-Role Review Checklist

Temporary single-member rule (`DEC-008`): Prince S reviews all three perspectives.
- **AI/ML Engineer**: `0%` numeric error & `0%` fabricated citation hard gates; stale data named first; uncertainty stated for Grade C / wide intervals.
- **Full-Stack Developer**: No hardcoded model name (`DEC-007`), server-side secret only (`AGENT.md` Rule 7), rate limit + daily cap + input cap + cache, zero PII logged.
- **Product Designer**: Plain-English refusals with short reasons, helpful structured-record fallback, zero `"safe"`/`"unsafe"`/`"live"` claims.
