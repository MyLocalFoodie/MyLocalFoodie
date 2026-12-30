#!/bin/sh
# Isolated production startup with a temporary signing key and local MongoDB.
set -eu
export PORT="${PORT:-10000}"
export MONGODB_DBNAME=food_smoke_test MONGO_DBNAME=food_smoke_test
export MONGODB_URI=mongodb://127.0.0.1:27017/food_smoke_test
unset JWT_SECRET_KEY REDIS_HOST
SECRET_KEY=$(python -c 'import secrets; print(secrets.token_hex(32))')
export SECRET_KEY
PATH="${PRODUCTION_BIN:+$PRODUCTION_BIN:}$PATH" ci/start.sh &
server=$!
trap 'kill "$server" 2>/dev/null || true' EXIT
base="http://127.0.0.1:$PORT"
curl -fsS --retry 10 --retry-delay 1 --retry-connrefused --max-time 30 "$base/readyz" >/dev/null
kill -0 "$server"
python - <<'PY'
import os
from time import monotonic

import requests

base = "http://127.0.0.1:" + os.environ["PORT"]
for path, expected in [("/healthz", "ok"), ("/readyz", "ready"), ("/", "Sign In")]:
    start = monotonic()
    response = requests.get(base + path, timeout=10, allow_redirects=False)
    assert response.status_code == 200, (path, response.status_code)
    assert response.headers["Strict-Transport-Security"].startswith("max-age=")
    if path == "/":
        assert expected in response.text
    else:
        assert response.json() == {"status": expected}
    print(path, round((monotonic() - start) * 1000, 1), "ms")
PY
python ci/browser_smoke.py
