FROM python:3.11-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV HF_HOME=/app/.cache/huggingface

COPY requirements.txt requirements-linux-py311.lock.txt ./
COPY scripts/check_dependency_lock.py ./scripts/check_dependency_lock.py

RUN python scripts/check_dependency_lock.py \
    && python -m pip install --no-cache-dir --upgrade pip \
    && python -m pip install --no-cache-dir -r requirements-linux-py311.lock.txt \
    && python -m pip check

COPY app ./app
COPY document_search ./document_search
COPY scripts ./scripts
COPY .env.example ./.env.example

EXPOSE 8000

CMD ["python", "-m", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
