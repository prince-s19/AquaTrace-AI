# ci

Cross-platform scripts invoked by `.github/workflows/` thin wrapper workflows (`AGENT.md` Section 5, `DEC-003`).
- `run_checks.py` — verifies pinned Python `3.12` and Node.js `v26.15.1` runtimes, then runs `pytest` and `npm --prefix web test`.
