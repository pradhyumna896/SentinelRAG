# syntax=docker/dockerfile:1.7

FROM python:3.12.8-slim AS builder
WORKDIR /build

RUN pip install --no-cache-dir --upgrade pip
RUN pip install --no-cache-dir --prefix=/install "streamlit>=1.40,<2.0" "httpx>=0.27,<1.0"

FROM python:3.12.8-slim AS runtime
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

RUN groupadd --gid 10001 sentinel \
    && useradd --uid 10001 --gid 10001 --create-home sentinel

WORKDIR /app
COPY --from=builder /install /usr/local
COPY --chown=10001:10001 services/ui ./services/ui

USER 10001:10001
EXPOSE 8501

CMD ["streamlit", "run", "services/ui/app.py", "--server.address=0.0.0.0", "--server.port=8501"]
