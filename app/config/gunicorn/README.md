### `app/config/gunicorn/README.md`

````md
# Gunicorn Configuration

This directory contains the production-ready Gunicorn configuration for the app.  
The primary file is **`gunicorn_config.py`**, which is both directly usable by Gunicorn *and* discoverable by the project’s config registry.

> Command to run:
>
> ```bash
> gunicorn -c app/config/gunicorn/gunicorn_config.py wsgi:application
> ```
>
> If you copy/symlink it to the project root as `gunicorn.conf.py`, then:
>
> ```bash
> gunicorn -c gunicorn.conf.py wsgi:application
> ```

## What this config provides

- Worker sizing based on CPU cores (`workers = 2 * cores + 1`)
- Sensible timeouts and graceful shutdowns
- Access & error logging (stdout/stderr by default)
- Security hardening (request size limits, forwarded IP support)
- Performance tweaks (preload app, sendfile, reuse_port)
- **Registry metadata** for auto-discovery (`CONFIG_NAMESPACE`, `CONFIGS`, etc.) so the central **config registry** can read/validate/merge settings without importing application code. :contentReference[oaicite:0]{index=0}

## Environment overrides

All values work out-of-the-box; you can override at runtime using env vars:

| Variable                | Purpose / Example                         | Default                    |
|-------------------------|--------------------------------------------|----------------------------|
| `GUNICORN_BIND`         | Bind address, e.g. `127.0.0.1:5000`       | `0.0.0.0:5000`             |
| `GUNICORN_WORKERS`      | Worker count (int)                         | `2*CPU+1`                  |
| `GUNICORN_THREADS`      | Threads per worker (int)                   | `2`                        |
| `GUNICORN_WORKER_CLASS` | `sync`, `gthread`, `gevent`, `eventlet`, …| `sync`                     |
| `GUNICORN_ACCESS_LOG`   | Access log file path or `-` (stdout)       | `-`                        |
| `GUNICORN_ERROR_LOG`    | Error log file path or `-` (stderr)        | `-`                        |
| `GUNICORN_LOG_LEVEL`    | `debug`, `info`, `warning`, `error`, `critical` | `info`                |
| `GUNICORN_RELOAD`       | Dev auto-reload on code change (`true/false`) | `false`                 |
| `GUNICORN_CHDIR`        | Chdir before loading app                   | `os.getcwd()`              |
| `GUNICORN_PID`          | Write PID file to this path                | *(unset)*                  |

> Notes
> - Request size limits: `limit_request_line=4094`, `limit_request_fields=100`, `limit_request_field_size=8190`.
> - Timeouts: `timeout=60`, `graceful_timeout=30`, `keepalive=2`.
> - Max-requests recycling to mitigate leaks: `max_requests=1000`, `max_requests_jitter=50`. :contentReference[oaicite:1]{index=1}

## Production tips

- **Behind a reverse proxy** (nginx/ALB): bind to `127.0.0.1:5000` and let the proxy terminate TLS and forward to Gunicorn.
- **Worker class**: start with `sync`. If you have long-lived I/O, consider `gthread` with higher `threads` (e.g., 8–16).
- **Sizing**: a good starting point is `workers = 2 * CPU + 1`, `threads = 2–8`. Benchmark for your workload.
- **Logging**: keep `accesslog=-` and `errorlog=-` for containerized deployments; let the platform aggregate logs.

## Development

Enable hot reload:

```bash
GUNICORN_RELOAD=true gunicorn -c app/config/gunicorn/gunicorn_config.py wsgi:application
````

> Do **not** use reload in production. 

## Registry integration (auto-discovery)

The file exposes:

* `CONFIG_NAMESPACE = "server.gunicorn"`
* `CONFIG_PRIORITY`, `CONFIG_VERSION`, `CONFIGS`
* `validate_config()`, `register_config(app, registry)`

Your central config registry can import the module and call these to validate/merge and expose a documented surface of Gunicorn settings across the app. 

````
