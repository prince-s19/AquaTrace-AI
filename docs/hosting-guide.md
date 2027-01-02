# AquaTrace AI — Final Hosting & Release Checklist

All code phases (**`B1` → `B17`**) are built and verified locally. Complete these steps in order when you are ready to host the live system. **Never paste any key or token into chat, files, or Git commits.**

---

## Step 1 — Hugging Face Hub & Private Scoring Space (`H5`, B11)

1. Sign in at `https://huggingface.co` and create:
   - One **private model repo** (e.g. `<username>/aquatrace-models`) containing the Colab-exported pure-JSON Ridge parameter bundle (`aquatrace_linear_json_v1`) + matching `models/run_record.json`.
   - One **private Docker Space** (`sdk: docker`, `app_port: 7860`, free CPU tier).
2. Add these Space secrets/variables in **Space Settings → Variables & Secrets**:
   - `AQUATRACE_MODEL_PATH` = path to the verified JSON model file inside container
   - `AQUATRACE_RUN_RECORD_PATH` = path to matching `run_record.json`
   - `AQUATRACE_ALLOWED_ORIGINS` = your Vercel production URL (comma-separated)
   - `HF_TOKEN` = read-only token (only if fetching from a private model repo)
3. Verify live endpoint: `GET https://<space-url>/health` returns HTTP `200` with `model_version` and `artefact_sha256`.

---

## Step 2 — Vercel Web Hosting (`H5`, B12 & B16) — LIVE

Production site is live at **`https://aquatrace-ai.vercel.app`** (`aquatrace-ai` project, GitHub auto-deploy on `main`).

1. Project settings (already configured on Vercel):
   - **Framework Preset**: `Next.js`
   - **Root Directory**: `web`
   - **Build Command**: `npm run build` (runs `prebuild` → `sync-release.mjs` for `public/release/` & `lib/chat-grounding/`)
   - **Output Directory**: **default / empty (`null`)** — **do NOT override to `out`**, because `web/next.config.mjs` serves `34` SSG-prerendered pages **plus** the dynamic **`POST /api/chat/`** Vercel serverless route handler (`DEC-060`).
   - **Node.js Version**: `26.x` (`web/package.json` `engines.node`; exact `26.15.1` local/CI pin enforced in `.nvmrc` & `ci/run_checks.py` per `DEC-005`/`DEC-062`).
2. Optional Environment Variables (Project Settings → Environment Variables):
   - `NEXT_PUBLIC_SCORING_SERVICE_URL` = your HF Space URL (enables `/scenario/` live calls & `/status/` health probe; map works identically without it!).
   - `NEXT_PUBLIC_MAP_TILE_URL` = dedicated tile provider URL before high public traffic (`DEC-007`).
3. Note on trailing slash: `trailingSlash: true` is enabled, so all API requests target **`/api/chat/`** (no `308` redirect hop).

---

## Step 3 — Gemini + Groq API Keys for Grounded Chat (`H6`, B14 & B15) — LIVE

Live server-side keys are configured in Vercel Environment Variables (**never `NEXT_PUBLIC_*`!**):

- `GEMINI_API_KEY` (Google AI Studio — primary)
- `GEMINI_MODEL` = `gemini-3.8-flash` (`DEC-059`, free tier, GA, no tools / no web search grounding)
- `GROQ_API_KEY` (Groq Console — fallback)
- `GROQ_MODEL` = `openai/gpt-oss-120b` (`DEC-059`)
- Deterministic verified-record fallback guarantees `0%` numeric error if both LLMs are unavailable or rejected by the verifier.

Verify endpoint health: `GET https://aquatrace-ai.vercel.app/api/chat/` returns `providersConfigured` (`gemini: true`, `groq: true`, `deterministicFallback: true`).

Optional offline/live evaluation bank check:
```powershell
.venv\Scripts\python.exe chat/evaluate_bank.py --mode deterministic
.venv\Scripts\python.exe chat/evaluate_bank.py --mode live --output chat/eval_results_live.json
```
Confirm `gate_status == "PASS"` (`0%` numeric/citation error, `>= 95%` refusal accuracy).

---

## Step 4 — Close `B13` Scheduled Refresh

- GitHub Actions workflow `.github/workflows/scheduled-refresh.yml` runs on the **5th of each month at `04:00 UTC`**.
- You can trigger a manual `dry-run` or `forced-failure-test` anytime from **Actions → Scheduled Refresh → Run workflow**.
- Record **3 consecutive passing scheduled runs** (run IDs + dates) in `docs/decision-log.md` to close `B13`.

---

## Step 5 — Zenodo DOI Release Archive (B17)

1. Sign in at `https://zenodo.org` and link `prince-s19/AquaTrace-AI` (or upload the release zip containing `release/results.json`, `release/sites.geojson`, `docs/data-card.md`, `docs/model-card.md`, `.zenodo.json`, and `CITATION.cff`).
2. Tag the verified GitHub release (`v0.2.0-level0-provisional`).
3. Once Zenodo mints the **real DOI**, record it in `CITATION.cff`, `docs/decision-log.md`, and `/downloads/`. **Never insert a placeholder DOI.**
