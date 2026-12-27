# ============================================================================
#      app/config/gunicorn/gunicorn_config.py
# ============================================================================

"""
Gunicorn Configuration for MyCookBook API - Production Ready

USAGE:
    gunicorn -c app/config/gunicorn/gunicorn_config.py wsgi:application
    # or, if copied/linked as gunicorn.conf.py:
    # gunicorn -c gunicorn.conf.py wsgi:application

Features:
- Worker configuration based on CPU cores
- Graceful timeouts and shutdowns
- Access and error logging
- Security configurations
- Performance optimizations
- Registry compatible (auto-discovery metadata/hooks)

Author: TechCorp25 Multi-Agent Code Review System
Date: October 24, 2025
"""

import multiprocessing
import os

# ----------------------------------------------------------------------------
# Registry metadata (auto-discovery by app/registries/config/config_registry.py)
# ----------------------------------------------------------------------------
CONFIG_NAMESPACE = "server.gunicorn"   # Registry key namespace
CONFIG_PRIORITY = 120                  # Higher overrides lower-priority configs
CONFIG_VERSION = "1.0.0"

# Configuration surface exposed to the registry for documentation/merging.
CONFIGS = {
    "settings": {
        "env_overrides": [
            "GUNICORN_BIND",
            "GUNICORN_WORKERS",
            "GUNICORN_THREADS",
            "GUNICORN_WORKER_CLASS",
            "GUNICORN_ACCESS_LOG",
            "GUNICORN_ERROR_LOG",
            "GUNICORN_LOG_LEVEL",
            "GUNICORN_RELOAD",
            "GUNICORN_CHDIR",
        ],
        "defaults": {
            "bind": "0.0.0.0:5000",
            "loglevel": "info",
            "worker_class": "gthread",
            "threads": 8,
            "preload_app": True,
            "reuse_port": True,
            "sendfile": True,
            "forwarded_allow_ips": "*",
        },
        "enabled": True,
    }
}


def validate_config(_merged) -> None:
    """
    Registry validator (soft): ensure workers > 0 and bind is present.
    """
    # If registry wants, it can read environment to validate runtime values.
    workers_env = os.environ.get("GUNICORN_WORKERS")
    if workers_env:
        try:
            w = int(workers_env)
            if w <= 0:
                raise ValueError("GUNICORN_WORKERS must be > 0")
        except ValueError as e:
            raise ValueError(f"Invalid GUNICORN_WORKERS: {e}")

    bind_env = os.environ.get("GUNICORN_BIND", "0.0.0.0:5000")
    if ":" not in bind_env:
        raise ValueError("GUNICORN_BIND must be in 'host:port' format")


def register_config(app, registry) -> None:
    """
    Optional hook invoked by the config registry after import. Registers an
    index block for convenient lookups and introspection.
    """
    registry.register_dict(
        key=f"{CONFIG_NAMESPACE}.index",
        mapping={
            "namespace": CONFIG_NAMESPACE,
            "version": CONFIG_VERSION,
            "module": __name__,
            "exposes": [
                "bind",
                "workers",
                "worker_class",
                "threads",
                "timeout",
                "graceful_timeout",
                "accesslog",
                "errorlog",
                "loglevel",
                "preload_app",
            ],
        },
        priority=CONFIG_PRIORITY,
    )

# ----------------------------------------------------------------------------
# Server Socket
# ----------------------------------------------------------------------------

# Bind address - host:port
# For local development: bind = "127.0.0.1:5000"
# For production (behind nginx): bind = "127.0.0.1:5000"
# For direct access: bind = "0.0.0.0:5000"
bind = os.environ.get('GUNICORN_BIND', '0.0.0.0:5000')

# Backlog - number of pending connections
backlog = 2048

# ----------------------------------------------------------------------------
# Worker Processes
# ----------------------------------------------------------------------------

# Number of worker processes
# Defaults to (2 * CPU cores) + 1 unless overridden
workers = int(os.environ.get('GUNICORN_WORKERS', multiprocessing.cpu_count() * 2 + 1))

# Worker class
# Options: 'sync', 'gthread', 'gevent', 'eventlet', 'tornado'
# 'sync' would cut off any chat answer that streams for longer than `timeout`
worker_class = os.environ.get('GUNICORN_WORKER_CLASS', 'gthread')

# Threads per worker (used for 'gthread'; ignored by 'sync')
threads = int(os.environ.get('GUNICORN_THREADS', 8))

# Max requests a worker processes before restart (helps mitigate memory leaks)
max_requests = 1000
max_requests_jitter = 50  # Add randomness to avoid thundering herd restarts

# Timeouts
timeout = 60            # Worker timeout (seconds); AI recipe generation can take ~50s
graceful_timeout = 30   # Graceful shutdown timeout
keepalive = 2           # Keep-alive timeout

# ----------------------------------------------------------------------------
# Logging
# ----------------------------------------------------------------------------

# Access log file
accesslog = os.environ.get('GUNICORN_ACCESS_LOG', '-')  # '-' means stdout

# Error log file
errorlog = os.environ.get('GUNICORN_ERROR_LOG', '-')    # '-' means stderr

# Log level: debug, info, warning, error, critical
loglevel = os.environ.get('GUNICORN_LOG_LEVEL', 'info')

# Access log format
# Vars: https://docs.gunicorn.org/en/stable/settings.html#access-log-format
access_log_format = (
    '%(h)s %(l)s %(u)s %(t)s "%(r)s" %(s)s %(b)s '
    '"%(f)s" "%(a)s" %(D)s'
)

# ----------------------------------------------------------------------------
# Process Naming
# ----------------------------------------------------------------------------

# Process name visible in process lists
proc_name = 'mycookbook-api'

# ----------------------------------------------------------------------------
# Server Mechanics
# ----------------------------------------------------------------------------

# Daemonize the Gunicorn process (run in background)
daemon = False

# Directory to store PID file
pidfile = os.environ.get('GUNICORN_PID', None)

# User and group to run workers as (set in production if needed)
# user = 'www-data'
# group = 'www-data'

# Temp directory for workers
worker_tmp_dir = None  # Correct Gunicorn setting name

# Respect X-Forwarded-* headers from reverse proxies (e.g., nginx)
forwarded_allow_ips = "*"

# ----------------------------------------------------------------------------
# Server Hooks
# ----------------------------------------------------------------------------

def on_starting(server):
    """Called just before the master process is initialized."""
    server.log.info("Starting MyCookBook API with Gunicorn")


def on_reload(server):
    """Called to recycle workers during a reload."""
    server.log.info("Reloading MyCookBook API")


def when_ready(server):
    """Called just after the server is started."""
    server.log.info(f"MyCookBook API is ready. Listening on: {bind}")
    server.log.info(f"Workers: {workers}, Threads per worker: {threads}, Class: {worker_class}")


def pre_fork(server, worker):
    """Called just before a worker is forked."""
    # Place to add per-worker pre-init if needed
    pass


def post_fork(server, worker):
    """Called just after a worker has been forked."""
    server.log.info(f"Worker spawned (pid: {worker.pid})")


def pre_exec(server):
    """Called just before a new master process is forked."""
    server.log.info("Forked child, re-executing.")


def worker_int(worker):
    """Called when a worker receives a SIGINT or SIGQUIT signal."""
    worker.log.info(f"Worker received INT or QUIT signal (pid: {worker.pid})")


def worker_abort(worker):
    """Called when a worker times out or receives SIGABRT."""
    worker.log.warning(f"Worker aborted (pid: {worker.pid})")


def pre_request(worker, req):
    """Called just before a worker processes the request."""
    # Custom per-request hooks/metrics can go here
    pass


def post_request(worker, req, environ, resp):
    """Called after a worker processes the request."""
    # Custom per-request hooks/metrics can go here
    pass


def child_exit(server, worker):
    """Called just after a worker has exited."""
    server.log.info(f"Worker exited (pid: {worker.pid})")


def worker_exit(server, worker):
    """Called just after a worker has been exited."""
    server.log.info(f"Worker exiting (pid: {worker.pid})")


def nworkers_changed(server, new_value, old_value):
    """Called when the number of workers is changed."""
    server.log.info(f"Workers changed from {old_value} to {new_value}")


def on_exit(server):
    """Called just before the master process exits."""
    server.log.info("Shutting down MyCookBook API")

# ----------------------------------------------------------------------------
# SSL Configuration (if terminating SSL at Gunicorn)
# ----------------------------------------------------------------------------
# Normally SSL terminates at a reverse proxy (e.g., nginx). Enable only if needed.
# keyfile = '/path/to/keyfile.key'
# certfile = '/path/to/certfile.crt'
# ssl_version = ssl.PROTOCOL_TLSv1_2
# cert_reqs = ssl.CERT_OPTIONAL
# ca_certs = '/path/to/ca_certs.crt'
# suppress_ragged_eofs = True
# do_handshake_on_connect = False
# ciphers = 'TLSv1.2+HIGH:!aNULL:!MD5'

# ----------------------------------------------------------------------------
# Security
# ----------------------------------------------------------------------------

# Limit request sizes (help mitigate certain attacks)
limit_request_line = 4094
limit_request_fields = 100
limit_request_field_size = 8190

# ----------------------------------------------------------------------------
# Development Settings
# ----------------------------------------------------------------------------

# Reload workers when code changes (development only). DO NOT use in production.
reload = os.environ.get('GUNICORN_RELOAD', 'false').lower() == 'true'

# Files to watch for changes (if reload=True)
reload_extra_files = []

# ----------------------------------------------------------------------------
# Performance Tuning
# ----------------------------------------------------------------------------

# Preload application before forking workers (faster startup; harder reloads)
preload_app = True

# Reuse port (allows zero-downtime restarts)
reuse_port = True

# Send files using sendfile() system call
sendfile = True

# Chdir to specified directory before loading apps
chdir = os.environ.get('GUNICORN_CHDIR', os.getcwd())

# ----------------------------------------------------------------------------
# End of file
# ----------------------------------------------------------------------------

__all__ = [
    "CONFIG_NAMESPACE",
    "CONFIG_PRIORITY",
    "CONFIG_VERSION",
    "CONFIGS",
    "validate_config",
    "register_config",
]
