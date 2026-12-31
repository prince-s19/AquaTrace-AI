---
title: AquaTrace AI Scoring Service
emoji: "🌊"
colorFrom: blue
colorTo: gray
sdk: docker
app_port: 7860
pinned: false
---

# AquaTrace AI — Scoring Service (`service/`)

Read-only FastAPI scoring service designed for a **Hugging Face Space (Docker free CPU tier)**.
It loads a verified, Colab-trained **pure JSON** Ridge parameter bundle (`DEC-013`, `DEC-041`) and never trains or stores personal data.

## Endpoints
- `GET /health` — service status, model version, commit hash, SHA256 checksum, cold-start notice.
- `POST /score` — validates a predictor vector and returns score, 90% conformal interval, category, and evidence grade.
- `POST /explain` — returns per-predictor linear contributions with a non-causal disclaimer.
- `POST /scenario` — evaluates one perturbed predictor within observed bounds (rate-limited).

## Required Environment Variables (platform secret store)
- `AQUATRACE_MODEL_PATH` — path to verified `*.json` linear parameter bundle (`aquatrace_linear_json_v1`).
- `AQUATRACE_RUN_RECORD_PATH` — path to matching `run_record.json` (`DEC-013`).
- `AQUATRACE_ALLOWED_ORIGINS` — comma-separated CORS allow-list (e.g. Vercel origin).
- `AQUATRACE_RATE_LIMIT_PER_MIN` — optional override (default in `config/service.json`).

## Local Run
```powershell
.venv\Scripts\python.exe -m uvicorn service.app:app --host 127.0.0.1 --port 7860
```

## Notes
- Docker was not installed on the local development machine during B11; container build verification runs when pushing to the Hugging Face Space (`H5`).
- The public Coastal risk map reads `release/results.json` directly and never waits for this service.
