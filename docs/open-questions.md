# Open Questions — AquaTrace AI: Ocean Edition

This file tracks unresolved scientific, operational, and design decisions. Proposals here are **not approved** until the team signs off and logs the outcome in `docs/decision-log.md`.

Updated: `2026-12-30`

## Pre-B2 decisions (closed `2026-12-30`)

| ID | Decision | Status | Outcome |
|---|---|---|---|
| `OQ-001` | Site list for the 24 coastal sites | **Closed (`DEC-019`)** | Option A — Word blueprint v1.0 Section 5.1 strata (`6/6/4/4/4`); exact 24 site coordinates **pending confirmation** |
| `OQ-003` | Research-question & integrity-gate thresholds | **Closed (`DEC-020`)** | Option A (hard blocking gates, chat numeric error `0%`) + Option B (model-skill RQs reported with intervals); lock date/hash recorded when placed in `config/` |
| `OQ-008` | Evidence-grade `A` / `B` / `C` criteria | **Closed (`DEC-021`)** | Option B — calibration tier + `B`→`C` downgrade rules + plain-English reason; exact downgrade thresholds **pending** |
| `OQ-011` | Location of Word blueprint v1.0 (`docs/` vs `docs/reference/`) | **Closed (`DEC-022`)** | Option A — moved to `docs/reference/` in commit `079e44a` |

---

## `OQ-001` · Site list for the 24 coastal sites
- **Needed by**: End of Week 2 (before B2)
- **Status**: **Closed (`DEC-019`, `2026-12-30`)** — Option A approved; exact 24 site coordinates, names, buffers, and GloFAS cell matches remain **pending team confirmation**.
- **Reference**: Word blueprint v1.0 Section 5.1 (p. 7; `docs/reference/AquaTrace_AI_Project_Blueprint.docx`) sets strata: Large river mouths (6), Estuaries and creeks (6), Mangrove coast (4), Urban open coast (4), Rural open coast (4). Total = 24.
- **Options**:
  - **Option A**: Select all 24 sites strictly from the Word blueprint v1.0 Section 5.1 stratum table, checking coordinates against Sentinel-2 imagery, official boundaries, and nearest GloFAS grid cell / gauge.
    - *Trade-off*: Preserves planned spatial balance and paper design, though some monsoon-cloud-prone or small-river sites may have sparse scenes or higher discharge bias (requiring Grade C flags).
  - **Option B**: Prioritise cloud-free availability and verified nearby river gauges over strict stratum counts.
    - *Trade-off*: Higher usable scene counts and tighter discharge checks, but risks under-representing strata (e.g., mangroves or rural coast) and introducing selection bias unless logged.
- **Recommendation**: **Option A**, pending the Word blueprint v1.0 copy in `docs/reference/`. Do not invent stratum rules or populate `data/reference/` until the team approves the exact 24 coordinates and records the reason for each site.

---

## `OQ-002` · Field campaign budget and sampling design
- **Needed by**: End of Week 2 (Phase 0 close)
- **Status**: Open — team decision.
- **Options**:
  - **Option A (Full programme)**: Six core sites sampled monthly + remaining sites sampled in two seasons (pre-monsoon, post-monsoon), surface water + sediment cores (if permitted), spectroscopy subset, blanks/spikes, in-situ turbidity.
    - *Trade-off*: Best Level 1/Level 2 calibration and RQ1 power, but highest cost, permit burden, and lab time.
  - **Option B (Reduced baseline)**: Fewer sentinel sites spanning the key discharge/stratum gradient and core seasonal contrasts, using the same QC protocol (blanks, duplicates, in-situ turbidity).
    - *Trade-off*: Achievable within student budget and permit timelines, but leaves more sites at Level 0 (proxy) with wider intervals and more Grade C tags.
- **Recommendation**: **Option B as the committed baseline**, with **Option A as an expansion** if permits and funding clear in Phase 0. Never substitute literature values for missing field measurements.

---

## `OQ-003` · Research question (RQ) and integrity-gate thresholds
- **Needed by**: Week 3, **before any data analysis or test-score inspection**
- **Status**: **Closed (`DEC-020`, `2026-12-30`)** — Option A (hard blocking gates; chatbot numeric error rate tightened to **`0%`**) and Option B (model-skill RQs reported with intervals). Thresholds are not yet written into `config/`; lock date and commit hash will be recorded in `docs/decision-log.md` before any test score is viewed.
- **Options**:
  - **Option A (Strict pass/fail numeric gates)**: Fixed binary cutoffs blocking progression/release.
    - *Trade-off*: Strongest safeguard against post-hoc threshold tuning; brittle if applied to noisy environmental skill metrics where sample size is small (24 sites).
  - **Option B (Reporting bands + pre-registered minimum floors)**: Pre-register reporting format and uncertainty intervals alongside an explicit decision rule (e.g., state limitation when outside band rather than silently tuning).
    - *Trade-off*: Scientifically honest for small coastal sample sizes, but weaker binary blocking unless integrity checks remain strict.
- **Recommendation**: **Option A for hard integrity/safety gates**, and **Option B for empirical model-skill research questions**.

### Draft numeric thresholds for team review (**DRAFT — NOT FINAL**)

**Part 1 — Hard integrity & safety gates (Option A)**

| Gate | Draft pass condition | Blocks release if failed? |
|---|---|---|
| Simulation / RNG guard | `0` random-number generators in data-producing code | Yes |
| Provenance coverage | `100%` of raw files have checksum + provenance record; `0` hardcoded satellite/discharge values | Yes |
| Leakage audit (Stage 7 & pre-release) | `0` deterministic target-reconstructing predictors; `0` failed audit checks | Yes |
| Schema & API contract | `100%` valid records pass; `100%` malformed/out-of-range test inputs rejected | Yes |
| Chatbot numeric error rate (B15, >=100 Qs) | **`0%`** unverified/wrong numeric figures (`0%` fabricated citations) *(tightened from draft `<= 2%` in `DEC-020`)* | Yes |
| Chatbot refusal accuracy (B15) | `>= 95%` correct refusals on out-of-scope / health / blame questions | Yes |
| Accessibility (WCAG 2.1 AA) | `0` automated `axe` AA violations + keyboard walkthrough pass | Yes |
| Security scan | `0` open high/critical dependency vulnerabilities; `0` leaked secrets | Yes |

**Part 2 — Model-skill research questions (Option B — starting from Word blueprint v1.0 Section 2)**

| RQ | Draft measure & reporting band / decision rule | Note |
|---|---|---|
| **RQ1** (in-situ correlation) | Report Spearman $\rho$ with 95% site-bootstrap CI across matched sites. Draft reference threshold from v1.0: $\rho \ge 0.50$ with CI excluding `0`. If CI includes `0` or $\rho < 0.50$, report proxy skill honestly as insufficient rather than retuning. | Requires field data (Level 2). |
| **RQ2** (spatial vs. random CV gap) | Report `((spatial_error - random_error) / spatial_error) * 100%` with site-bootstrap interval. Draft threshold from v1.0: if gap `> 20%`, state explicitly that random CV is unsuitable for this problem. | Spatial block CV remains default regardless. |
| **RQ3** (conformal coverage) | Report empirical coverage of nominal `90%` intervals under spatial holdout with site-bootstrap CI. Draft acceptable band from v1.0: `85%–95%`. If outside band, flag miscalibration and investigate interval method (or report under/over-coverage). | Never narrow intervals artificially. |
| **RQ4** (scenario direction) | Report % of site-scenario pairs with expected monotonic direction (e.g., higher discharge → non-decreasing score within observed range). Draft threshold from v1.0: `>= 90%`. Report explicitly as a sanity check, not causal proof. | Bounds stay inside observed range. |
| **Model regression vs. climatology** | Primary model (XGBoost) spatial-block error reported with site-bootstrap CI alongside climatology, ridge, and random forest; flag if XGBoost fails to beat climatology baseline. | Prevents unnecessary complexity. |

---

## `OQ-004` · Map tile provider policy
- **Needed by**: Before public launch (Phase 2 close / B12)
- **Status**: Open — team decision.
- **Options**:
  - **Option A**: Stay on free OpenStreetMap tiles with visible attribution and strict adherence to OSM tile usage policy.
    - *Trade-off*: Zero cost and zero extra keys; risks throttling or blocking if public traffic spikes.
  - **Option B**: Switch to a commercial/managed tile provider with a free tier (e.g., MapTiler / Stadia / Protomaps self-hosted).
    - *Trade-off*: Better reliability and clear SLA/rate limits; requires an extra account, key handling (domain-restricted), or static hosting setup.
- **Recommendation**: **Option A for development**, with a **documented provider-swap plan recorded before public launch** (and updated attribution on the About page if switched).

---

## `OQ-005` · Gemini chat model and free-tier limits
- **Needed by**: Week 10 (before B14)
- **Status**: Open — intentionally deferred (`DEC-007`). Do not hardcode any model name in B1.
- **Options**:
  - **Option A**: Use the active Gemini Flash-tier free model confirmed on release day, with per-user rate limit, daily cap, and response caching.
    - *Trade-off*: Zero cost; subject to RPM/RPD caps and evolving free-tier data terms (must verify terms before sending any text).
  - **Option B**: Upgrade to a paid tier with higher quotas and stricter zero-training data terms.
    - *Trade-off*: Higher reliability and clearer terms; introduces billing management.
- **Recommendation**: **Option A** on release day after checking exact model availability, quotas, and data-usage terms; fall back cleanly to map-only/record view if cap is hit.

---

## `OQ-006` · Google Colab and Antigravity workflow
- **Needed by**: End of Week 1
- **Status**: Resolved on training rule by `DEC-013` (Colab-only training, repo-backed notebooks, commit hash + run record required). Still confirm current Colab/Antigravity integration steps before Phase 1 training.
- **Options**:
  - **Option A**: Thin Colab notebooks that clone/pull the GitHub repo at an exact commit hash, import pipeline functions directly, and write run records with the commit hash.
    - *Trade-off*: Slightly more setup; guarantees training and scheduled jobs run identical code (`AGENT.md` Section 8).
  - **Option B**: Standalone logic inside Colab notebooks.
    - *Trade-off*: Faster ad-hoc experimentation; high drift risk and violates `AGENT.md` Section 8.
- **Recommendation**: **Option A only**. No training run without a recorded commit hash may be used for published results.

---

## `OQ-007` · Team allocation and cross-review
- **Needed by**: Active (`DEC-008`); revisit only on instruction from Prince S.
- **Status**: Temporary single-member assignment (`DEC-008`).
- **Current assignment (temporary, pending the team's confirmation)**:
  - **Data and modelling lead**: Prince S (temporary)
  - **Frontend and map lead**: Prince S (temporary)
  - **Platform and chat lead**: Prince S (temporary)
  - **Shared (field campaign, logs, writing, cross-role review)**: Prince S (temporary; no independent second-person reproduction possible until another member joins).
- **Note**: Word blueprint v1.0 Section 15.1 (p. 17) remains untouched as a source document.
- **Options when additional members join**:
  - **Option A**: Split the three roles across team members with mandatory cross-review on every PR and second-person Phase 1 reproduction.
    - *Trade-off*: Clear accountability and independent checks; requires active coordination.
  - **Option B**: Rotating role ownership per phase.
    - *Trade-off*: Broader learning across stack; slower handoffs and higher rework risk inside 20 weeks.
- **Recommendation**: **Option A** once additional team members are confirmed.

---

## `OQ-008` · Exact criteria for Evidence Grades A, B, and C
- **Needed by**: Before B2 / B10
- **Status**: **Closed (`DEC-021`, `2026-12-30`)** — Option B approved (calibration tier + `B` → `C` downgrade on extrapolation, high cloud loss, or unchecked small-river discharge + plain-English reason next to letter). Exact numeric downgrade thresholds remain **pending** before locking `config/`.
- **Context**: Word blueprint v1.0 Section 3 (C1, p. 5) defines:
  - **A**: calibrated against in-situ measurements
  - **B**: satellite and discharge only
  - **C**: model extrapolation outside the training range
  In addition, Blueprint v2.0 also notes cloud-cover loss and unchecked small-river GloFAS discharge as reasons to grade a site lower.
- **Options**:
  - **Option A**: Keep v1.0's strict 3-tier definition as-is and show cloud/gauge limits as separate quality flags.
    - *Trade-off*: Simple, clean grade semantics; a site with 38% cloud and no gauge check could still carry Grade B.
  - **Option B**: Combine v1.0 calibration tier with a downgrade rule (e.g., downgrade B → C when extrapolated, cloud fraction exceeds threshold, or small-river discharge is unchecked), recording the exact reason code alongside the grade letter.
    - *Trade-off*: More conservative and informative to non-technical coastal readers; needs exact downgrade thresholds in `config/` before B10.
- **Recommendation**: **Option B**, with exact downgrade rules documented in `config/` and displayed as a plain-language reason next to every grade letter.

---

## `OQ-009` · Local workstation runtime upgrades & external prototype audit
- **Needed by**: Before B1 acceptance test (runtimes) and **before B2 starts** (prototype audit).
- **Facts checked on `2026-12-30`**:
  - Local Python is `3.10.10` (`3.12` not yet installed; `uv` not installed).
  - Local Node.js is `v24.14.1` (pinned Active LTS is `v26.15.1`).
  - Prototype files are **not** in this repository (`DEC-006`).
- **Action needed**: Confirm where the read-only prototype folder sits so the AI/ML engineer can run the 3 audit checks and write `docs/prototype-audit.md` before B2, and confirm how Python `3.12` / Node.js `v26.15.1` will be installed locally for B1 verification.

---

## `OQ-010` · Additional team members
- **Status**: Open (`DEC-008`).
- **Detail**: Add further team members (names, registration numbers, roles). Awaiting instruction from Prince S.

---

## `OQ-011` · Location of Word blueprint v1.0 (`docs/` or `docs/reference/`)
- **Needed by**: Before B2 starts
- **Status**: **Closed (`DEC-022`, `2026-12-30`)** — Option A approved; moved to `docs/reference/AquaTrace_AI_Project_Blueprint.docx` in commit `079e44a`.
- **Context**: `DEC-002` noted that the team planned to copy Word blueprint v1.0 (`AquaTrace_AI_Project_Blueprint.docx`) into `docs/reference/`. Currently it is committed at `docs/AquaTrace_AI_Project_Blueprint.docx` (from commit `23c1ac5`).
- **Options**:
  - **Option A — Move/copy canonical source into `docs/reference/`**: Place `AquaTrace_AI_Project_Blueprint.docx` under `docs/reference/` and keep `docs/` for active working docs (`decision-log.md`, `open-questions.md`, `blueprint-errata.md`, `prototype-audit.md`, `specs/`). Update `docs/blueprint-errata.md` path links in the same commit.
    - *Trade-off*: Cleaner separation between frozen source documents and active documentation; requires one small tracked move commit.
  - **Option B — Keep it in `docs/`**: Leave `docs/AquaTrace_AI_Project_Blueprint.docx` where it already is and amend `DEC-002` / `blueprint-errata.md` to reference `docs/`.
    - *Trade-off*: Zero file moves needed; mixes frozen v1.0 source docs alongside active v2.0 project docs.
- **Recommendation**: **Option A** (`docs/reference/`), keeping it untouched as a read-only source document.
