# AquaTrace AI: Ocean Edition

**Live production:** https://aquatrace-ai.vercel.app

Reproducible coastal screening system covering **24 verified Bay of Bengal and Gulf of Mannar coastal zones** (`2025-01` to `2025-12`), built from real Copernicus Sentinel-2 L2A, ERA5, and EWDS GloFAS v4.0 records with SHA256 provenance receipts, spatial cross-validation, conformal uncertainty intervals, hard-blocking release gates, an expressive Material Design 3 web map (English default, opt-in Tamil in `/settings/`), and **Aqua AI** — a floating, screen-aware grounded assistant with strict 5-layer guardrails.

> **Important claim limits (`AGENT.md` Section 2):**
> - **Sentinel-2 does not detect microplastic particles.** Current scores are **Level 0 uncalibrated relative optical proxy scores** (`turbidity_index`).
> - **No beach, swimming, seafood, or regulatory safety advice.** Bands are internal 2025 quartiles only.
> - **Scheduled data, never "live":** Active release badge reads `"Updated monthly (scheduled)"`.
> - **0 in-situ field samples yet:** Evidence grades are `A = 0`, `B = 272`, `C = 16`.

## Architecture

| Component | Folder | Tech & Role |
|---|---|---|
| Data & audit pipeline | `pipeline/`, `config/` | Pure-real-data (`DEC-018`) Copernicus provenance, SCL masking, indices, Stage 7 leakage audit, Stage 11 release gate |
| Model training (Colab ONLY) | `models/` | `DEC-013`: `.fit()` runs ONLY in Google Colab; Ridge (`alpha = 100.0`) served as primary model |
| Versioned release bundle | `release/` | `v0.2.0-level0-provisional` (`288` Appendix B records, `24` GeoJSON sites, `50` B3 provenance receipts) |
| Scoring service | `service/` | FastAPI container (pure-JSON Ridge loader, zero `pickle`, fail-closed `DEC-013` checks, `/health`, `/score`, `/explain`, `/scenario`, opt-in alerts contract) |
| Coastal risk map (Web) | `web/` | Next.js `16.5.3` (`34` SSG pages + `ƒ /api/chat`), unified **Onyx · Grapefruit Pink · Papaya Whip** M3 UI, Leaflet on OpenStreetMap, Recharts `3.11.3` + HTML tables, Scenario page, Offline PWA, Print/PDF report, `EN`/`தமிழ்` in `/settings/` (`0` `axe` WCAG 2.1 AA violations) |
| **Aqua AI** floating guide | `web/components/BeaconChat.tsx`, `web/lib/chat/`, `chat/` | Free-floating `@aicss/react` Flower avatar (cursor tracking, interaction-reactive emotions, safe Markdown-lite formatting, screen-aware `Explain`, two-site compare cards). **5-layer guardrails**: sanitizer + PII-free rate limiter, strict scope/refusal firewall, server-side release re-lookup, **Gemini (`gemini-3.8-flash`) → Groq (`openai/gpt-oss-120b`) → deterministic verified-record fallback** (`0%` numeric/citation error, zero web browsing) |
| Scheduled refresh & CI | `ci/`, `.github/workflows/` | Thin wrappers (`DEC-003`), monthly cron `0 4 5 * *`, forced-failure guard, pointer-only rollback, `gitleaks`, `ruff`, RNG/fit/secret scanners |

## Local Reproducible Run (Python `3.12.10` & Node.js `v26.15.1`)

```powershell
# 1. Full CI (RNG guard, DEC-013 Colab-only fit guard, run-record check, secret scan, pytest, Vitest)
.venv\Scripts\python.exe ci/run_checks.py

# 2. B15 106-question grounded chat evaluation (offline deterministic mode)
.venv\Scripts\python.exe chat/evaluate_bank.py --mode deterministic

# 3. Web build (34 SSG pages + /api/chat) + Vitest (16) + Playwright E2E + axe WCAG 2.1 AA (42)
npm --prefix web test
npm --prefix web run build
npm --prefix web run test:e2e

# 4. Web dependency security audit
npm --prefix web audit
```

## Key Documents
- [AGENT.md](AGENT.md) — project hard rules & claim boundaries
- [docs/data-card.md](docs/data-card.md) · [docs/model-card.md](docs/model-card.md)
- [docs/decision-log.md](docs/decision-log.md) (`DEC-001` to `DEC-062`)
- [docs/security-and-load-review.md](docs/security-and-load-review.md)
- [docs/hosting-guide.md](docs/hosting-guide.md) — checklist for Vercel (live), Gemini/Groq (live), Hugging Face Space (`H5`), scheduled runs (`B13`), & Zenodo DOI (`B17`)
- [data/field/README.md](data/field/README.md) — future Level 1 / Level 2 field campaign checklist to unlock `RQ1`

## Team (`DEC-008`)
- **Prince S** — temporary sole owner (Data & modelling, Frontend & map, Platform & chat)
- **Ms. Anu Priya A** — project guide
