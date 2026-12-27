# -*- coding: utf-8 -*-
"""
app/utils/security/csp_utils.py

Production-grade Content Security Policy (CSP) utilities for Flask apps.

Highlights
----------
- Per-request nonce generation for inline <script> / <style> (Jinja-ready)
- Report-only vs enforce mode (config/env driven)
- Sensible, extensible defaults with allowlists
- View-level CSP exemption decorator
- Small, dependency-free (no Talisman), plays well behind a reverse proxy
- Auto-discovery exports for the utils registry

App Config / Environment Keys (all optional)
--------------------------------------------
CSP_ENABLED=true
CSP_MODE=enforce                     # 'enforce' or 'report-only'
CSP_REPORT_URI=/csp/report
CSP_ADD_STRICT_DYNAMIC=false         # adds 'strict-dynamic' (advanced)
CSP_INCLUDE_HTTPS=true               # allow generic https: in default-src/script-src/style-src
CSP_ALLOW_UNSAFE_INLINE_STYLE=true   # TEMPORARY: Allow inline styles for Tailwind CDN (dev only)
CSP_ALLOW_DATA_IMG=true              # allow data: in img-src
CSP_ALLOW_EVAL=false                 # if true, append 'unsafe-eval' to script-src

# Comma-separated additional sources (space is trimmed)
CSP_EXTRA_SCRIPT_SRC=
CSP_EXTRA_STYLE_SRC=
CSP_EXTRA_IMG_SRC=
CSP_EXTRA_FONT_SRC=
CSP_EXTRA_CONNECT_SRC=
CSP_EXTRA_FRAME_SRC=

Usage (quick)
-------------
from app.utils.security.csp_utils import init_csp, csp_nonce

app = Flask(__name__)
init_csp(app)

# In Jinja templates:
# <script nonce="{{ csp_nonce() }}"> ... </script>

# To exempt a route:
# from app.utils.security.csp_utils import csp_exempt
# @bp.route("/debug")
# @csp_exempt
# def debug(): ...

Security Notes
--------------
- Nonce is random per request. Never cache pages containing nonced inline scripts
  without also varying on the nonce header/meta (or disable caching).
- Prefer external scripts with SRI where possible.
"""
from __future__ import annotations

import os
import re
import secrets
import logging
from typing import Dict, List, Optional, Set, Union, Iterable

from flask import current_app, request, g

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# helpers: config parsing with safe defaults
# ---------------------------------------------------------------------------
def _as_bool(v, default: bool) -> bool:
    if isinstance(v, bool):
        return v
    if v is None:
        return default
    s = str(v).strip().lower()
    if s in {"1", "true", "yes", "y", "on"}:
        return True
    if s in {"0", "false", "no", "n", "off"}:
        return False
    return default


def _csv(v: Optional[str]) -> List[str]:
    if not v:
        return []
    return [part.strip() for part in v.split(",") if part.strip()]


def _cfg(app) -> dict:
    """Read effective configuration from app.config or environment with sane defaults."""
    cfg = getattr(app, "config", {}) if app else {}

    enabled = _as_bool(cfg.get("CSP_ENABLED", os.getenv("CSP_ENABLED", "true")), True)
    mode = (cfg.get("CSP_MODE", os.getenv("CSP_MODE", "enforce")) or "enforce").strip().lower()
    report_uri = cfg.get("CSP_REPORT_URI", os.getenv("CSP_REPORT_URI"))

    add_strict_dynamic = _as_bool(
        cfg.get("CSP_ADD_STRICT_DYNAMIC", os.getenv("CSP_ADD_STRICT_DYNAMIC", "false")), False
    )
    include_https = _as_bool(
        cfg.get("CSP_INCLUDE_HTTPS", os.getenv("CSP_INCLUDE_HTTPS", "true")), True
    )
    allow_inline_style = _as_bool(
        cfg.get("CSP_ALLOW_UNSAFE_INLINE_STYLE", os.getenv("CSP_ALLOW_UNSAFE_INLINE_STYLE", "false")), False
    )
    allow_data_img = _as_bool(
        cfg.get("CSP_ALLOW_DATA_IMG", os.getenv("CSP_ALLOW_DATA_IMG", "true")), True
    )
    allow_eval = _as_bool(
        cfg.get("CSP_ALLOW_EVAL", os.getenv("CSP_ALLOW_EVAL", "false")), False
    )

    extras = {
        "script-src": _csv(cfg.get("CSP_EXTRA_SCRIPT_SRC", os.getenv("CSP_EXTRA_SCRIPT_SRC"))),
        "style-src": _csv(cfg.get("CSP_EXTRA_STYLE_SRC", os.getenv("CSP_EXTRA_STYLE_SRC"))),
        "img-src": _csv(cfg.get("CSP_EXTRA_IMG_SRC", os.getenv("CSP_EXTRA_IMG_SRC"))),
        "font-src": _csv(cfg.get("CSP_EXTRA_FONT_SRC", os.getenv("CSP_EXTRA_FONT_SRC"))),
        "connect-src": _csv(cfg.get("CSP_EXTRA_CONNECT_SRC", os.getenv("CSP_EXTRA_CONNECT_SRC"))),
        "frame-src": _csv(cfg.get("CSP_EXTRA_FRAME_SRC", os.getenv("CSP_EXTRA_FRAME_SRC"))),
    }

    return {
        "enabled": enabled,
        "mode": "report-only" if mode == "report-only" else "enforce",
        "report_uri": report_uri,
        "add_strict_dynamic": add_strict_dynamic,
        "include_https": include_https,
        "allow_inline_style": allow_inline_style,
        "allow_data_img": allow_data_img,
        "allow_eval": allow_eval,
        "extras": extras,
    }


# ---------------------------------------------------------------------------
# CSP Manager
# ---------------------------------------------------------------------------
class CSPManager:
    """
    Content Security Policy Manager. Maintains a base directive map and
    renders a per-request header string (injecting nonce where applicable).
    """

    def __init__(self, app=None):
        self.app = app
        self.enabled = True
        self.mode = "enforce"
        self.report_uri: Optional[str] = None
        self.add_strict_dynamic = False
        self.include_https = True
        self.allow_inline_style = False
        self.allow_data_img = True
        self.allow_eval = False

        # base directives (without nonce; sets for uniqueness)
        self.directives: Dict[str, Set[str]] = self._default_directives()

        # load configuration and attach to app if provided
        if app is not None:
            self.init_app(app)

    # -----------------------
    # initialization & defaults
    # -----------------------
    def init_app(self, app) -> None:
        cfg = _cfg(app)
        self.app = app
        self.enabled = cfg["enabled"]
        self.mode = cfg["mode"]
        self.report_uri = cfg["report_uri"]
        self.add_strict_dynamic = cfg["add_strict_dynamic"]
        self.include_https = cfg["include_https"]
        self.allow_inline_style = cfg["allow_inline_style"]
        self.allow_data_img = cfg["allow_data_img"]
        self.allow_eval = cfg["allow_eval"]

        # add generic https: if requested
        if self.include_https:
            for k in ("default-src", "script-src", "style-src"):
                self.directives.setdefault(k, set()).add("https:")

        # data: images if allowed
        if self.allow_data_img:
            self.directives.setdefault("img-src", set()).add("data:")

        # unsafe-eval if explicitly allowed
        if self.allow_eval:
            self.directives.setdefault("script-src", set()).add("'unsafe-eval'")

        # extras from config/env
        for dkey, extras in cfg["extras"].items():
            for src in extras:
                self.add_source(dkey, src)

        # stash in app extensions
        app.extensions = getattr(app, "extensions", {})
        app.extensions["csp"] = self

        # per-request nonce before view
        @app.before_request
        def _gen_nonce():
            if not getattr(g, "_csp_nonce", None):
                g._csp_nonce = secrets.token_urlsafe(16)

        # after request header injection
        app.after_request(self._add_csp_header)

        # jinja context helper
        @app.context_processor
        def _inject_csp_nonce():
            return {"csp_nonce": csp_nonce}

        logger.info(
            "CSP initialized: enabled=%s mode=%s report_uri=%s https=%s inline_style=%s data_img=%s strict_dynamic=%s",
            self.enabled, self.mode, self.report_uri, self.include_https,
            self.allow_inline_style, self.allow_data_img, self.add_strict_dynamic
        )

    def _default_directives(self) -> Dict[str, Set[str]]:
        # Sane, web-app friendly defaults; extend via config.
        return {
            "default-src": {"'self'"},
            "base-uri": {"'self'"},
            "object-src": {"'none'"},
            # Allow common CDNs you've referenced previously (kept minimal here).
            "script-src": {
                "'self'",
                "https://apis.google.com",
                "https://accounts.google.com",
                "https://cdnjs.cloudflare.com",
                "https://code.jquery.com",
            },
            "style-src": {
                "'self'",
                "https://fonts.googleapis.com",
                "https://cdnjs.cloudflare.com",
            },
            "img-src": {
                "'self'",
                "https://filedn.eu",
                "https://lh3.googleusercontent.com",
                "https://via.placeholder.com",
                "https://fonts.gstatic.com",
            },
            "font-src": {
                "'self'",
                "https://fonts.gstatic.com",
                "https://cdnjs.cloudflare.com",
            },
            "connect-src": {
                "'self'",
                "https://accounts.google.com",
                "https://oauth2.googleapis.com",
                "https://www.googleapis.com",
                "https://gmail.googleapis.com",
                "https://tasks.googleapis.com",
            },
            "frame-src": {
                "'self'",
                "https://accounts.google.com",
            },
        }

    # -----------------------
    # mutation helpers
    # -----------------------
    def add_source(self, directive: str, sources: Union[str, Iterable[str]]) -> None:
        if isinstance(sources, str):
            sources = [sources]
        self.directives.setdefault(directive, set()).update(sources)

    def remove_source(self, directive: str, source: str) -> None:
        if directive in self.directives:
            self.directives[directive].discard(source)

    def remove_directive(self, directive: str) -> None:
        self.directives.pop(directive, None)

    # -----------------------
    # header building (per-request)
    # -----------------------
    def _header_value_for_request(self) -> str:
        """
        Render CSP header string for the current request, injecting the per-request nonce
        into script-src and style-src. Returns a full CSP policy string.
        """
        # clone sets so we can safely mutate for this request
        working: Dict[str, List[str]] = {k: sorted(v) for k, v in self.directives.items()}

        nonce = csp_nonce()  # always exists due to before_request
        if nonce:
            script_vals = working.setdefault("script-src", [])
            style_vals = working.setdefault("style-src", [])

            # add nonce-* to scripts and styles
            script_vals.append(f"'nonce-{nonce}'")
            style_vals.append(f"'nonce-{nonce}'")

            # optionally add strict-dynamic (advanced; requires nonced trusted loader)
            if self.add_strict_dynamic:
                if "strict-dynamic" not in script_vals:
                    script_vals.append("'strict-dynamic'")

            # optionally add 'unsafe-inline' to style-src if explicitly allowed
            if self.allow_inline_style and "'unsafe-inline'" not in style_vals:
                style_vals.append("'unsafe-inline'")

        parts: List[str] = []
        for directive, sources in working.items():
            if not sources:
                continue
            parts.append(f"{directive} {' '.join(sources)}")

        # add reporting
        if self.report_uri:
            parts.append(f"report-uri {self.report_uri}")

        return "; ".join(parts)

    def _add_csp_header(self, response):
        """Flask after_request hook to inject CSP header (unless exempt)."""
        try:
            if not self.enabled:
                return response

            if getattr(g, "_csp_exempt", False):
                return response

            header_name = (
                "Content-Security-Policy-Report-Only"
                if self.mode == "report-only"
                else "Content-Security-Policy"
            )
            response.headers[header_name] = self._header_value_for_request()
            return response
        except Exception as exc:
            # Do not break responses if CSP building fails; log and continue.
            logger.error("Failed to build CSP header: %s", exc, exc_info=True)
            return response

    # -----------------------
    # convenience presets
    # -----------------------
    def add_google_auth_sources(self) -> None:
        """Convenience: add sources needed for Google OAuth flows."""
        self.add_source("script-src", ["https://accounts.google.com", "https://apis.google.com"])
        self.add_source("connect-src", ["https://accounts.google.com", "https://oauth2.googleapis.com", "https://www.googleapis.com"])
        self.add_source("frame-src", "https://accounts.google.com")
        self.add_source("img-src", "https://lh3.googleusercontent.com")


# ---------------------------------------------------------------------------
# request-scoped helpers
# ---------------------------------------------------------------------------
def csp_nonce() -> str:
    """
    Get the current request's CSP nonce (generates one if missing).
    Use this in templates: nonce="{{ csp_nonce() }}"
    """
    n = getattr(g, "_csp_nonce", None)
    if not n:
        n = secrets.token_urlsafe(16)
        g._csp_nonce = n
    return n


def csp_exempt(view_func):
    """
    Decorator to mark a view as CSP-exempt (no CSP header will be added).
    Useful for debug tools or special endpoints.
    """
    def _wrapped(*args, **kwargs):
        g._csp_exempt = True
        return view_func(*args, **kwargs)

    # Preserve name/attrs for Flask
    _wrapped.__name__ = getattr(view_func, "__name__", "csp_exempt_view")
    _wrapped.__doc__ = getattr(view_func, "__doc__", "")
    _wrapped.__module__ = getattr(view_func, "__module__", __name__)
    return _wrapped


# ---------------------------------------------------------------------------
# public init
# ---------------------------------------------------------------------------
def init_csp(app) -> CSPManager:
    """
    Initialize CSP for the given Flask app, registering lifecycle hooks
    and Jinja context helpers. Returns the CSPManager instance.
    """
    mgr = CSPManager(app)
    # Expose convenience attributes for easy access elsewhere
    app.csp = mgr
    logger.info("Content Security Policy initialized (mode=%s, enabled=%s)", mgr.mode, mgr.enabled)
    return mgr


# ---------------------------------------------------------------------------
# Registry exports (for auto-discovery / auto-registration)
# ---------------------------------------------------------------------------
UTIL_NAMESPACE = "security"
UTIL_EXPORTS = {
    "CSPManager": CSPManager,
    "init_csp": init_csp,
    "csp_nonce": csp_nonce,
    "csp_exempt": csp_exempt,
}


def init_utils(app=None, registry=None) -> None:
    """
    Optional hook executed by the utils registry when this module is loaded.
    Creates the CSP manager if an app is provided; otherwise, a later call
    to init_csp(app) can be made in your app factory.
    """
    try:
        if app is not None:
            init_csp(app)
            logger.info("csp_utils initialized and attached to Flask app.")
        else:
            logger.info("csp_utils loaded (no app provided at import time).")
    except Exception as exc:
        logger.warning("csp_utils init: %s", exc)


__all__ = [
    "CSPManager",
    "init_csp",
    "csp_nonce",
    "csp_exempt",
    "UTIL_NAMESPACE",
    "UTIL_EXPORTS",
    "init_utils",
]
