# data/field

Real in-situ field samples and laboratory records tagged with the protocol version (`AGENT.md` Section 5).
**Zero fabricated rows (`DEC-018`):** Never substitute literature values, estimates, or synthetic data for missing field measurements.

## Current Status
- Field records ingested: **`0`**
- Active release stage: **Level 0** (uncalibrated optical proxy; `A = 0`, `B = 272`, `C = 16`)
- **`RQ1` status**: `not_testable_no_field_data`

## When Real Field Data Is Collected (Unlocking Level 1 / Level 2 & `RQ1`)

1. Place **raw field/lab files** inside `data/field/` tagged with the sampling protocol version (e.g., `turbidity_field_v1.csv`, `microplastic_lab_v1.csv`).
2. Required core columns per record:
   - `site_id` (matching one of the 24 verified IDs in `release/sites.geojson`)
   - `sample_date_utc` (ISO `YYYY-MM-DD`)
   - `protocol_version` (documented SOP version)
   - `target_level` (`1` = field turbidity NTU/SPM, `2` = laboratory-verified microplastic concentration with polymer confirmation & QA blanks)
   - `measured_value` and `unit`
   - `qa_status` (blank/control verification flag)
   - `operator_ref` / `lab_ref` (**no personal names/PII** in public release files)
3. Re-run `B6`/`B7` dataset preparation and leakage audit (`pipeline/`), confirming zero target echo.
4. **Retrain ONLY in Google Colab (`DEC-013`)** at a recorded Git commit hash:
   - Evaluates **`RQ1`** (Spearman ρ with 95% CI against independent in-situ records — never Level 0 proxy).
   - Promotes matching records from Grade `B` → Grade `A` automatically via the evidence-grade rubric (`config/evidence_grades.json`).
5. Run Stage 11 release gate (`B10`) and publish a new release version (never overwrite `v0.2.0-level0-provisional`).
