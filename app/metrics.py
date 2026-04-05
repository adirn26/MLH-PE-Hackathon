import time, threading, os, logging

logger = logging.getLogger(__name__)
_lock = threading.Lock()
_metrics = {
    "requests_total": 0,
    "requests_by_status": {},
    "requests_by_method": {},
    "requests_by_endpoint": {},
    "errors_total": 0,
    "latency_sum_ms": 0.0,
    "latency_count": 0,
    "latency_max_ms": 0.0,
    "cache_hits": 0,
    "cache_misses": 0,
}


def record_request(status_code, method, endpoint, latency_ms):
    with _lock:
        _metrics["requests_total"] += 1
        sc = str(status_code)
        _metrics["requests_by_status"][sc] = _metrics["requests_by_status"].get(sc, 0) + 1
        _metrics["requests_by_method"][method] = _metrics["requests_by_method"].get(method, 0) + 1
        _metrics["requests_by_endpoint"][endpoint] = _metrics["requests_by_endpoint"].get(endpoint, 0) + 1
        if status_code >= 400:
            _metrics["errors_total"] += 1
        _metrics["latency_sum_ms"] += latency_ms
        _metrics["latency_count"] += 1
        if latency_ms > _metrics["latency_max_ms"]:
            _metrics["latency_max_ms"] = latency_ms


def record_cache(hit=True):
    with _lock:
        _metrics["cache_hits" if hit else "cache_misses"] += 1


def get_metrics():
    import psutil
    with _lock:
        s = {k: (dict(v) if isinstance(v, dict) else v) for k, v in _metrics.items()}
    s["latency_avg_ms"] = round(s["latency_sum_ms"] / s["latency_count"], 2) if s["latency_count"] else 0.0
    s["error_rate_pct"] = round((s["errors_total"] / s["requests_total"]) * 100, 2) if s["requests_total"] else 0.0
    proc = psutil.Process(os.getpid())
    mem = proc.memory_info()
    s["system"] = {
        "cpu_percent": psutil.cpu_percent(interval=0),
        "memory_rss_mb": round(mem.rss / 1024 / 1024, 2),
        "memory_percent": round(proc.memory_percent(), 2),
        "pid": os.getpid(),
        "threads": threading.active_count(),
    }
    return s


def setup_metrics_middleware(app):
    @app.before_request
    def _start():
        from flask import g
        g.start_time = time.time()

    @app.after_request
    def _record(response):
        from flask import g, request
        start = getattr(g, "start_time", None)
        if start:
            record_request(response.status_code, request.method, request.path, (time.time() - start) * 1000)
        return response
