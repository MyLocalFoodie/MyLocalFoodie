#!/usr/bin/env python3
# ============================================================================
#                              run.py
#                   Application Entry Point for MyLocalFoodie
# ============================================================================
# - Loads env, configures sys.path, Windows UTF-8 console
# - Optional preflight: verify imports (env-gated)
# - Starts Flask app via factory
# ============================================================================

import os
import sys
import importlib
from pathlib import Path

# --------------------------- Windows console UTF-8 ---------------------------
if sys.platform == 'win32':
    try:
        import locale
        locale.setlocale(locale.LC_ALL, 'en_US.UTF-8')
    except Exception:
        pass
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
        sys.stderr.reconfigure(encoding='utf-8', errors='replace')

# ----------------------------- Project root on path --------------------------
PROJECT_ROOT = Path(__file__).parent
sys.path.insert(0, str(PROJECT_ROOT))

# ------------------------------- Load .env file ------------------------------
try:
    from dotenv import load_dotenv  # type: ignore
    env_path = PROJECT_ROOT / '.env'
    if env_path.exists() and not os.getenv("FLASK_SKIP_DOTENV") and os.getenv("FLASK_ENV") != "testing":
        load_dotenv(env_path)
        print(f"[OK] Loaded environment from {env_path}")
    else:
        print(f"[WARNING] .env file not found at {env_path}")
except ImportError:
    print("[WARNING] python-dotenv not installed. Using system env only.")

# --------------------------- Import verification -----------------------------
def verify_imports(modules: list[str]) -> bool:
    """
    Attempts to import each module path; prints OK/FAIL lines.
    Returns True if all succeeded, False otherwise.
    """
    print("\n=== Preflight: Verifying critical imports ===")
    ok_all = True
    for mod in modules:
        try:
            m = importlib.import_module(mod)
            loc = getattr(m, "__file__", "built-in")
            print(f"{mod:50s} -> OK  ({loc})")
        except Exception as e:
            ok_all = False
            print(f"{mod:50s} -> FAIL ({e.__class__.__name__}: {e})")
    print("=== Import verification: {} ===\n".format("PASS" if ok_all else "FAIL"))
    return ok_all

# Curated list aligned to the integrated directory structure
PRESTART_MODULES = [
    # Chatbot core (API v1)
    "app.api.v1.chatbot.core.chatbot",
    "app.api.v1.chatbot.responses",
    "app.api.v1.chatbot.conversation_logger",

    # Maestro utilities (utils registry driven)
    "app.utils.chatbot.maestro.maestro_enhanced_cache_utils",
    "app.utils.chatbot.maestro.maestro_security_utils",
    "app.utils.chatbot.maestro.maestro_performance_monitor_utils",

    # Chatbot configuration
    "app.config.chatbot.maestro_config",
]

def should_verify_imports(debug_flag: bool) -> bool:
    """
    Decide whether to run verification:
    - If VERIFY_IMPORTS is set, honor it.
    - Else default to True in debug, False otherwise.
    """
    env_val = os.environ.get("VERIFY_IMPORTS")
    if env_val is not None:
        return env_val.strip().lower() in ("1", "true", "yes", "on")
    return bool(debug_flag)

# ----------------------------- Create Flask app ------------------------------
from app import create_app

config_name = os.environ.get('FLASK_ENV', 'development')
app = create_app(config_name)

# Run import verification after app factory (so sys.path/config are ready)
DEBUG_DEFAULT = app.debug and os.environ.get('FLASK_DEBUG', 'true').lower() in ('1', 'true', 'yes')
if should_verify_imports(DEBUG_DEFAULT):
    all_ok = verify_imports(PRESTART_MODULES)
    strict = os.environ.get("STRICT_IMPORT_VERIFY", "0").strip().lower() in ("1", "true", "yes", "on")
    if strict and not all_ok:
        print("[FATAL] Import verification failed and STRICT_IMPORT_VERIFY=1. Aborting.")
        sys.exit(1)

# ------------------------------- Dev server run ------------------------------
if __name__ == '__main__':
    host = os.environ.get('FLASK_HOST', '127.0.0.1')
    port = int(os.getenv('PORT') or os.getenv('FLASK_PORT', 5000))
    debug = DEBUG_DEFAULT

    print(f"""
============================================================
          MyLocalFoodie Application Starting
============================================================
  Environment: {config_name}
  Debug Mode:  {debug}
  Host:        {host}
  Port:        {port}
  Verify Imps: {should_verify_imports(debug)}
  Strict Verify:{os.environ.get("STRICT_IMPORT_VERIFY", "0")}
============================================================
    """)

    app.run(
        host=host,
        port=port,
        debug=debug,
        use_reloader=debug,
        threaded=True,
    )
