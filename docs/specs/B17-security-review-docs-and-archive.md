# B17 Specification — Security & Load Review, Final Docs, Restore Drill, and Zenodo Archive

- **Status**: **Implemented & verified locally (`86` pytest, `8` Vitest, `28` E2E/axe, `0` vulns, `0` secrets); awaiting `H5`/`H6` hosting & manual Zenodo DOI upload** (`2026-12-31`, `DEC-047`)
- **Build item**: B17 (`AGENT.md` Sections 3, 7, 9, and 11; Blueprint v2.0 Sections 15, 17, 18, 19, and 20)
- **Prerequisite**: B1–B16 verified locally
- **Date drafted**: `2026-12-31`
- **Owner**: Prince S (temporary — all roles, `DEC-008`)

---

## 1. Goal

Complete final release hardening, **automated security/secret scanning**, **basic load verification**, **backup restore drill** (`Blueprint Section 18`), **final documentation (`README.md`, review notes)**, and **Zenodo DOI archive metadata** (`.zenodo.json`, `CITATION.cff`, release SHA256 manifest) so the repository is ready for hosting (`H5` + `H6`), final DOI minting, and presentation freeze.

## 2. Outputs (when approved)

- `ci/check_no_secrets.py` — repo-wide static secret scan checking for API key patterns (`AIza...`, `gsk_...`, `hf_...`, `cdsapi` tokens, private keys) across committed code/config/docs (wired into `ci/run_checks.py`!).
- `docs/security-and-load-review.md` — documented review covering:
  - `npm --prefix web audit` (`0` vulnerabilities)
  - `ci/check_no_secrets.py` (`0` findings)
  - `ci/check_no_rng.py` (`0` violations)
  - `ci/check_no_local_fit.py` (`0` violations)
  - `ci/check_model_run_record.py` (`1` valid record)
  - FastAPI `/score` + `/scenario` burst load & latency check (`TestClient` sequential burst timing + rate-limit `429` confirmation)
  - Backup restore drill verifying `release/versions/v0.2.0-level0-provisional/` reproduces active `release/results.json` & `sites.geojson` byte-for-byte via SHA256!
- `.zenodo.json` & `CITATION.cff` — academic citation metadata listing Prince S (temporary sole author per `DEC-008`), guide Ms. Anu Priya A, licence, keywords, and honest Level 0 proxy description (zero fake DOI — DOI field added **only** after Zenodo mints a real DOI!).
- `README.md` — clean project root README summarizing architecture, local reproducible run commands, claim limits, and pointers to Data Card, Model Card, and `docs/hosting-guide.md`.
- `docs/hosting-guide.md` — one-stop checklist for Prince S covering **Hugging Face Hub + private Space (`H5`)**, **Vercel (`H5`)**, **`GEMINI_API_KEY` + `GROQ_API_KEY` (`H6`)**, **3 scheduled `B13` runs**, and **Zenodo DOI upload**.

## 3. Acceptance Tests

1. `ci/check_no_secrets.py` exits `0` across the entire repo (plus negative unit test confirming a fake `AIza...`/`gsk_...` pattern is caught!).
2. `npm --prefix web audit` exits `0` (`0` high/critical vulnerabilities).
3. FastAPI burst test confirms latency < threshold and rate limit triggers `429` cleanly without crashing.
4. Restore drill script confirms `release/versions/v0.2.0-level0-provisional/` SHA256 matches `release/current.json` and `release/results.json` byte-for-byte.
5. `.zenodo.json` and `CITATION.cff` parse cleanly as valid JSON/YAML with **zero fake DOI**.
6. Full `python ci/run_checks.py`, `npm --prefix web run build`, and `npm --prefix web run test:e2e` pass with zero failures and zero unlogged skips.

## 4. Out of Scope (explicitly human/hosting steps)

- Uploading to Zenodo & minting the real DOI (requires Prince S Zenodo account sign-in).
- Provisioning live HF Space, Vercel project, `GEMINI_API_KEY`, and `GROQ_API_KEY` (`H5`/`H6`).
- Collecting physical field samples (`data/field/` long-term campaign).
