from prometheus_client import Counter, Histogram

REQUEST_COUNT = Counter(
    "scalerag_requests_total",
    "Total ScaleRAG requests"
)

REQUEST_LATENCY = Histogram(
    "scalerag_request_latency_seconds",
    "Request latency"
)
