# app/utils/chatbot/maestro/__init__.py
# -*- coding: utf-8 -*-
"""
Maestro utilities package (chatbot).

Provides a stable import surface for Maestro-specific utils and a
package-level initializer that cooperates with the utils auto-loader.

Modules (registry-facing):

- maestro_openai_helper_utils
- maestro_openai_wrapper_utils
- maestro_enhanced_cache_utils
- maestro_guardrails_utils
- maestro_performance_monitor_utils
- maestro_security_utils
"""

from __future__ import annotations

from typing import Any, Callable, Dict
import importlib
import logging

log = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Performance
# ---------------------------------------------------------------------------

try:
    from .maestro_performance_monitor_utils import (
        PerfMonitor,
        MetricWindow,
        get_perf_monitor,
    )

    # Backwards-compatible aliases (if any legacy code used these names)
    PerformanceMonitor = PerfMonitor
    get_performance_monitor = get_perf_monitor
except Exception:  # keep package import resilient
    PerfMonitor = None  # type: ignore[assignment]
    MetricWindow = None  # type: ignore[assignment]
    PerformanceMonitor = None  # type: ignore[assignment]

    def get_perf_monitor(*_args: Any, **_kwargs: Any):  # type: ignore[no-redef]
        raise RuntimeError("maestro_performance_monitor_utils not available")

    def get_performance_monitor(*_args: Any, **_kwargs: Any):  # type: ignore[no-redef]
        raise RuntimeError("maestro_performance_monitor_utils not available")


# ---------------------------------------------------------------------------
# Security
# ---------------------------------------------------------------------------

try:
    from .maestro_security_utils import (
        ValidationError,
        SecurityUtils,
        get_security_utils,
    )
except Exception:
    ValidationError = None  # type: ignore[assignment]
    SecurityUtils = None  # type: ignore[assignment]

    def get_security_utils(*_args: Any, **_kwargs: Any):  # type: ignore[no-redef]
        raise RuntimeError("maestro_security_utils not available")


# ---------------------------------------------------------------------------
# Cache
# ---------------------------------------------------------------------------

try:
    from .maestro_enhanced_cache_utils import (
        CacheItem,
        EnhancedCache,
        get_maestro_cache,
    )
except Exception:
    CacheItem = None  # type: ignore[assignment]
    EnhancedCache = None  # type: ignore[assignment]

    def get_maestro_cache(*_args: Any, **_kwargs: Any):  # type: ignore[no-redef]
        raise RuntimeError("maestro_enhanced_cache_utils not available")


# ---------------------------------------------------------------------------
# OpenAI helper + wrapper
# ---------------------------------------------------------------------------

try:
    from .maestro_openai_helper_utils import (
        OpenAIHelper,
        get_openai_helper,
    )
except Exception:
    OpenAIHelper = None  # type: ignore[assignment]

    def get_openai_helper(*_args: Any, **_kwargs: Any):  # type: ignore[no-redef]
        raise RuntimeError("maestro_openai_helper_utils not available")

# Wrapper (compat layer, optional)
try:
    from .maestro_openai_wrapper_utils import (
        complete_chat,
        complete_chat_stream,
    )
except Exception:
    complete_chat = None  # type: ignore[assignment]
    complete_chat_stream = None  # type: ignore[assignment]


__all__ = [
    # Perf
    "PerfMonitor",
    "MetricWindow",
    "PerformanceMonitor",
    "get_perf_monitor",
    "get_performance_monitor",
    # Security
    "ValidationError",
    "SecurityUtils",
    "get_security_utils",
    # Cache
    "CacheItem",
    "EnhancedCache",
    "get_maestro_cache",
    # OpenAI core
    "OpenAIHelper",
    "get_openai_helper",
    # OpenAI wrapper (compat)
    "complete_chat",
    "complete_chat_stream",
    # Init helper
    "init_package",
]


def init_package(app, registry=None) -> Dict[str, Callable[..., Any]]:
    """
    Initialize all Maestro utility modules against the given Flask app and utils registry.

    Safe to call multiple times. This is optional; your utils_registry can also
    auto-discover modules directly, but init_package offers a single explicit hook.

    Returns:
        dict of convenience callables, e.g.:
            {
              "get_perf_monitor": lambda: get_perf_monitor(app),
              "get_security_utils": lambda: get_security_utils(app),
              ...
            }
    """
    registered: Dict[str, Callable[..., Any]] = {}

    module_names = (
        "maestro_performance_monitor_utils",
        "maestro_security_utils",
        "maestro_enhanced_cache_utils",
        "maestro_openai_helper_utils",
        "maestro_openai_wrapper_utils",
        "maestro_guardrails_utils",
        "maestro_hr_context_utils",  # new: ensure HR context utils are initialised
    )


    for mod_name in module_names:
        try:
            mod = importlib.import_module(f"{__name__}.{mod_name}")
            if hasattr(mod, "init_utils"):
                mod.init_utils(app, registry)  # type: ignore[attr-defined]
        except Exception as e:
            app.logger.warning("Maestro utils init skipped for %s: %s", mod_name, e)

    # Handy lambdas for app-scoped singletons
    try:
        registered["get_perf_monitor"] = lambda: get_perf_monitor(app)
        registered["get_performance_monitor"] = lambda: get_performance_monitor(app)
    except Exception:
        pass

    try:
        registered["get_security_utils"] = lambda: get_security_utils(app)
    except Exception:
        pass

    try:
        registered["get_maestro_cache"] = lambda: get_maestro_cache(app)
    except Exception:
        pass

    try:
        registered["get_openai_helper"] = lambda: get_openai_helper(app)
    except Exception:
        pass

    return registered
