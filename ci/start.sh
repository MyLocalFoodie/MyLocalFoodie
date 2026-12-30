#!/bin/sh
set -eu
export FLASK_ENV=production FLASK_DEBUG=0 FLASK_SKIP_DOTENV=1
exec gunicorn --bind "0.0.0.0:${PORT:-10000}" 'app:create_app()'
