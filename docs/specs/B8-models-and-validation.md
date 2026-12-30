# B8 Specification Stub — Models, Nested Tuning, Spatial Validation, Ablations

- **Status**: Stub note only — **not started, not approved** (do not start before B7's acceptance test passes)
- **Date noted**: `2026-12-30`
- **Owner**: Prince S (temporary — all roles, `DEC-008`)

> Full B8 specification (goal, inputs, outputs, out-of-scope list, and all model/validation acceptance tests) will be written when the build reaches B8.

---

## Required acceptance checks carried from `DEC-013` (Training Location Rule)

Model training runs **only in Google Colab** — never on the local machine, CI runner, or scoring service. When B8 is built, the following checks are mandatory and must pass before B8 is marked done:

1. **Colab-only fitting guard in `ci/`**:
   - Fails if any file in `pipeline/` or `models/` calls a fitting function outside a file explicitly marked as a Colab entry point.
   - Define the exact AST/pattern check (and Colab entry-point marker convention) in the full B8 specification.
   - CI jobs load a versioned model artefact and never train; any CI run that attempts to fit a model must fail.
2. **Model artefact run-record check**:
   - Every trained model artefact must have an accompanying run record naming:
     - the **Colab session**,
     - the exact **Git commit hash** pulled before training, and
     - the **data window** used.
   - Training logic must be imported from the repository (no training logic existing only inside notebook cells), with outputs (trained model, audit output, run record) written to Hugging Face Hub or `release/` with the commit hash.
3. **Retraining / refresh boundary (cross-reference to B13)**:
   - Scheduled refresh (B13) executes scoring and release stages only; retraining is a manual Colab run approved by Prince S and recorded as a new model version.
