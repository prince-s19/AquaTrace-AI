# AquaTrace AI Scoring Service (Hugging Face Space — Docker, port 7860)
# Python 3.12 slim image, non-root user, pinned pure-JSON Ridge inference (DEC-013, DEC-041).

FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

RUN useradd --create-home --uid 1000 appuser

WORKDIR /app

COPY service/requirements.lock /app/service/requirements.lock
RUN pip install --no-deps -r /app/service/requirements.lock || pip install -r /app/service/requirements.lock

COPY config/service.json /app/config/service.json
COPY ci/check_model_run_record.py /app/ci/check_model_run_record.py
COPY ci/__init__.py /app/ci/__init__.py
COPY service/__init__.py /app/service/__init__.py
COPY service/schemas.py /app/service/schemas.py
COPY service/model_loader.py /app/service/model_loader.py
COPY service/rate_limit.py /app/service/rate_limit.py
COPY service/app.py /app/service/app.py

USER appuser

EXPOSE 7860

CMD ["uvicorn", "service.app:app", "--host", "0.0.0.0", "--port", "7860"]
