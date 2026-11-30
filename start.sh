#!/bin/sh
set -e
python manage.py migrate --noinput
python manage.py seed_items
python manage.py bootstrap_admin
if [ "$DEMO_MODE" = "1" ]; then python manage.py seed_demo; fi
exec gunicorn config.wsgi:application --bind 0.0.0.0:${PORT:-8000} --workers ${WEB_CONCURRENCY:-2} --access-logfile -
