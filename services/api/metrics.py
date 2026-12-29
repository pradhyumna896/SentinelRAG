"""Prometheus metrics for SentinelRAG API observability."""

from prometheus_client import Counter, Histogram

REQUESTS_TOTAL = Counter(
    "sentinelrag_requests_total",
    "Total number of /v1/query requests processed",
    ["route", "grounded"],
)

REFUSALS_TOTAL = Counter(
    "sentinelrag_refusals_total",
    "Total number of low-confidence refusals",
    ["route"],
)

QUERY_LATENCY_SECONDS = Histogram(
    "sentinelrag_query_latency_seconds",
    "Latency of /v1/query requests in seconds",
    ["route"],
    buckets=(0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 15.0, 30.0, 60.0),
)
