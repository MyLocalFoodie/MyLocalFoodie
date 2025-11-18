# app/utils/chatbot/maestro/maestro_performance_monitor_utils.py
# -*- coding: utf-8 -*-
"""
Lightweight performance metrics & timing helpers for Maestro features.

Key points:
- Avoids hard dependency on `psutil` (degrades gracefully if unavailable).
- Provides a dependency-free timing decorator and simple moving average.
- Registry-friendly init so this module can be auto-discovered by
  app.utils.utils_registry without side effects.

Safe to import during preflight checks.
"""

from __future__ import annotations

import time
from collections import deque
from dataclasses import dataclass, field
from typing import Any, Callable, Deque, Dict, Optional, Tuple, TypeVar
from contextlib import contextmanager
from logging import getLogger

log = getLogger(__name__)

# psutil is optional
try:
    import psutil  # type: ignore
    _HAS_PSUTIL = True
except Exception:  # pragma: no cover - optional dependency
    psutil = None  # type: ignore
    _HAS_PSUTIL = False


T = TypeVar("T")


@dataclass
class MetricWindow:
    """A small fixed-size window for basic rolling stats."""
    maxlen: int = 200
    values: Deque[float] = field(default_factory=lambda: deque(maxlen=200))

    def add(self, v: float) -> None:
        self.values.append(float(v))

    @property
    def avg(self) -> float:
        if not self.values:
            return 0.0
        return sum(self.values) / len(self.values)

    @property
    def count(self) -> int:
        return len(self.values)


class PerfMonitor:
    """
    Simple performance monitor: records durations and (optionally) process stats.
    """

    def __init__(self, window: int = 200) -> None:
        self.exec_ms = MetricWindow(maxlen=window)
        self.errors = 0
        self.calls = 0

    # --------------------------------------------------------------------- #
    # Timing helpers
    # --------------------------------------------------------------------- #

    @contextmanager
    def timing(self) -> Any:
        """Context manager that records wall time in milliseconds."""
        start = time.perf_counter()
        try:
            yield
        except Exception:
            self.errors += 1
            raise
        finally:
            elapsed_ms = (time.perf_counter() - start) * 1000.0
            self.exec_ms.add(elapsed_ms)
            self.calls += 1

    def timed(self, fn: Callable[..., T]) -> Callable[..., T]:
        """Decorator that records duration for function calls."""

        def wrapper(*args: Any, **kwargs: Any) -> T:
            with self.timing():
                return fn(*args, **kwargs)

        # Expose monitor on the wrapper for inspection in tests, etc.
        setattr(wrapper, "_perf_monitor", self)
        return wrapper  # type: ignore

    # --------------------------------------------------------------------- #
    # Process stats (optional)
    # --------------------------------------------------------------------- #

    def process_stats(self) -> Dict[str, Any]:
        """
        Return lightweight process stats. If psutil isn't installed, we return
        a minimal structure to avoid hard failures in import verifications.
        """
        if not _HAS_PSUTIL:
            return {
                "cpu_percent": None,
                "rss_bytes": None,
                "note": "psutil not installed; stats disabled",
            }

        try:
            proc = psutil.Process()  # type: ignore[name-defined]
            with proc.oneshot():
                mem = proc.memory_info()
                cpu_percent = proc.cpu_percent(interval=0.0)  # non-blocking
                return {
                    "cpu_percent": cpu_percent,
                    "rss_bytes": getattr(mem, "rss", None),
                }
        except Exception as e:
            log.debug("process_stats failed: %s", e)
            return {
                "cpu_percent": None,
                "rss_bytes": None,
                "note": "psutil error; stats disabled",
            }

    # --------------------------------------------------------------------- #
    # Snapshot
    # --------------------------------------------------------------------- #

    def snapshot(self) -> Dict[str, Any]:
        """Return a single dict summarizing current performance state."""
        stats = self.process_stats()
        return {
            "calls": self.calls,
            "errors": self.errors,
            "avg_exec_ms": self.exec_ms.avg,
            "window": self.exec_ms.count,
            "proc": stats,
        }


# --------------------------------------------------------------------------- #
# App-scoped helper
# --------------------------------------------------------------------------- #

def get_perf_monitor(app) -> PerfMonitor:
    """
    Return the app-scoped PerfMonitor singleton for Maestro.

    Stored under:
        app.extensions["maestro"]["perf_monitor"]
    """
    store = app.extensions.setdefault("maestro", {})
    monitor = store.get("perf_monitor")

    if isinstance(monitor, PerfMonitor):
        return monitor

    monitor = PerfMonitor()
    store["perf_monitor"] = monitor
    log.info("Maestro PerfMonitor created (psutil=%s)", _HAS_PSUTIL)
    return monitor


# --------------------------------------------------------------------------- #
# Legacy registry-friendly hook (backwards compatible)
# --------------------------------------------------------------------------- #

def utils_init(app: Optional[Any] = None) -> None:
    """
    Legacy init hook. Kept for backwards compatibility.

    If a registry/system calls this, we attach a PerfMonitor to
    app.extensions for reuse.
    """
    try:
        if app is None:
            return
        _ = get_perf_monitor(app)
        log.info("Maestro PerfMonitor ready via utils_init (psutil=%s)", _HAS_PSUTIL)
    except Exception as e:
        log.warning("utils_init (perf) registration issue: %s", e)


# --------------------------------------------------------------------------- #
# Utils Registry integration
# --------------------------------------------------------------------------- #

# Namespace for this module's exports when registered in utils_registry.
UTIL_NAMESPACE = "chatbot.maestro.perf"

# Explicit exports so utils_registry doesn't rely purely on __all__ heuristics.
UTIL_EXPORTS = {
    "PerfMonitor": PerfMonitor,
    "MetricWindow": MetricWindow,
    "get_perf_monitor": get_perf_monitor,
}

def init_utils(app, registry=None) -> None:
    """
    Utils auto-loader entrypoint (called by utils_registry).

    - Ensures the PerfMonitor singleton exists on the app.
    - Optionally registers helpers into the utils registry.
    """
    # Keep legacy behaviour
    utils_init(app)

    if registry is not None:
        try:
            # Prefer explicit registration if registry supports it
            if hasattr(registry, "register_class"):
                registry.register_class(f"{UTIL_NAMESPACE}.PerfMonitor", PerfMonitor)
                registry.register_class(f"{UTIL_NAMESPACE}.MetricWindow", MetricWindow)
            if hasattr(registry, "register_func"):
                registry.register_func(
                    f"{UTIL_NAMESPACE}.get_perf_monitor", get_perf_monitor
                )
        except Exception as e:
            app.logger.debug(
                "[maestro-perf-utils] utils registry registration skipped: %s", e
            )


__all__ = [
    "PerfMonitor",
    "MetricWindow",
    "get_perf_monitor",
    "utils_init",
    "init_utils",
]
