# syntax=docker/dockerfile:1.7

FROM python:3.12.8-slim AS builder
WORKDIR /build

RUN pip install --no-cache-dir --upgrade pip
COPY pyproject.toml ./
COPY services ./services
RUN pip install --no-cache-dir --prefix=/install \
    --extra-index-url https://download.pytorch.org/whl/cpu \
    .

FROM python:3.12.8-slim AS runtime
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    HF_HOME=/home/sentinel/.cache/huggingface

RUN groupadd --gid 10001 sentinel \
    && useradd --uid 10001 --gid 10001 --create-home sentinel

WORKDIR /app
COPY --from=builder /install /usr/local
COPY --chown=10001:10001 services ./services
COPY --chown=10001:10001 data ./data

USER 10001:10001
EXPOSE 8000

CMD ["uvicorn", "services.api.main:app", "--host", "0.0.0.0", "--port", "8000"]
