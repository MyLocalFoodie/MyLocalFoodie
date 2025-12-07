# app/api/v1/chatbot/core/chatbot.py
# -*- coding: utf-8 -*-
"""
chatbot.core.chatbot

- CLI entrypoint `main()` used by run.py and console_scripts.
- Provides a WSGI `app` for Gunicorn/Waitress.
- Uses the application factory (create_app) instead of importing a global app.

IMPORTANT:
This module deliberately does NOT import `generate_response` (or the responses
module) at import time. That was the source of the preflight failure reported:
    ImportError: cannot import name 'generate_response' from '...responses'
All response generation happens inside the blueprint (bp.py), not here.
"""

from __future__ import annotations

import os
import sys
import argparse
import logging
from typing import Optional

from flask import Flask

logger = logging.getLogger(__name__)

# Reuse the existing top-level factory; this module is only a thin wrapper around it.
try:
    from app import create_app as _root_create_app  # the project's main factory
except Exception as e:  # pragma: no cover
    # Fall back to a local factory if the project factory name changes in the future.
    _root_create_app = None  # type: ignore[assignment]


def create_flask_app() -> Flask:
    """Create the Flask application via the project's main factory."""
    if _root_create_app is None:
        raise RuntimeError("create_app not available from 'app'. Please ensure project factory exists.")
    app = _root_create_app()

    # Optionally register this core blueprint explicitly if your auto-discovery
    # doesn't scan `app.api.v1.chatbot`. If you rely on auto-discovery confined
    # to `app.api.v1.feature.*`, you can still mount this manually:
    try:
        from .bp import bp as chatbot_core_bp  # local import to avoid scan-time side effects
        app.register_blueprint(chatbot_core_bp)
        app.logger.info("Registered chatbot core blueprint at /api/v1/chatbot/core")
    except Exception as bp_exc:
        # If your registry adds it automatically or the package is not required, keep going.
        app.logger.debug("chatbot-core blueprint not mounted explicitly: %s", bp_exc)

    return app


# -------------- CLI --------------

def _add_common_args(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--host", default=os.environ.get("FLASK_RUN_HOST", "0.0.0.0"), help="Bind host")
    parser.add_argument("--port", default=int(os.environ.get("FLASK_RUN_PORT", "5000")), type=int, help="Bind port")
    parser.add_argument("--debug", action="store_true", default=bool(os.environ.get("FLASK_DEBUG", "1") == "1"))
    parser.add_argument("--server", choices=("flask", "waitress"), default=os.environ.get("CHATBOT_SERVER", "flask"))


def main(argv: Optional[list[str]] = None) -> None:  # pragma: no cover - CLI
    """CLI entrypoint compatible with run.py preflight usage."""
    argv = list(sys.argv[1:] if argv is None else argv)

    parser = argparse.ArgumentParser(prog="chatbot.core", description="Chatbot core server")
    _add_common_args(parser)
    args = parser.parse_args(argv)

    host: str = args.host
    port: int = args.port

    # Logging: keep consistent with project logging configuration
    logging.getLogger("werkzeug").setLevel(logging.INFO)

    flask_app = create_flask_app()

    if args.server == "waitress":
        try:
            from waitress import serve
        except Exception:
            logger.error("[chatbot.core.chatbot] Waitress not installed; use `pip install waitress` or choose --server flask")
            sys.exit(1)
        logger.info("[chatbot.core.chatbot] Starting with waitress on %s:%s", host, port)
        serve(flask_app, host=host, port=port)
        return

    debug = bool(args.debug)
    logger.info("[chatbot.core.chatbot] Starting Flask server on %s:%s (debug=%s)", host, port, debug)
    flask_app.run(host=host, port=port, debug=debug, threaded=True)


# WSGI entrypoint (optional; handy for some hosts)
app = None
try:
    app = create_flask_app()
except Exception:
    # Avoid raising during module import if environment isn't ready yet.
    # The CLI path will still work (e.g., python -m app.api.v1.chatbot.core.chatbot).
    pass


if __name__ == "__main__":  # pragma: no cover
    main()
