#!/bin/sh
# Evaluate each file independently so a large service cannot mask a gap elsewhere.
set -eu
for file in \
    app/utils/auth/login_lockout.py \
    app/api/v1/features/calendar/services/calendar_access_services.py \
    app/services/payslips/au_tax.py \
    app/services/payslips/payslips_services.py \
    app/services/rostering/rostering_services.py \
    app/services/costs/wages.py \
    app/services/recipes/recipes_services.py \
    app/services/photos/photos_services.py \
    app/services/profiles/profiles_services.py \
    app/services/maestro/maestro_access_services.py \
    app/services/maestro/maestro_services.py
do
    python -m coverage report --fail-under=90 --precision=2 "$file"
done
