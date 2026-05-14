from __future__ import annotations

import logging
import time
from collections import Counter
from contextlib import contextmanager


logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
logger = logging.getLogger("codebase-assistant")


class MetricsRegistry:
    def __init__(self) -> None:
        self.counters = Counter()
        self.latencies_ms: list[float] = []

    def increment(self, key: str) -> None:
        self.counters[key] += 1

    @contextmanager
    def track_latency(self, operation: str):
        start = time.perf_counter()
        try:
            yield
            self.increment(f"{operation}.success")
        except Exception:
            self.increment(f"{operation}.failure")
            logger.exception("%s failed", operation)
            raise
        finally:
            elapsed = (time.perf_counter() - start) * 1000
            self.latencies_ms.append(elapsed)
            logger.info("%s latency_ms=%.2f", operation, elapsed)

    def snapshot(self) -> dict:
        return {
            "counters": dict(self.counters),
            "requests": self.counters.get("http.request", 0),
            "avg_latency_ms": round(sum(self.latencies_ms) / len(self.latencies_ms), 2) if self.latencies_ms else 0,
        }


metrics = MetricsRegistry()

