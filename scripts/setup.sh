#!/bin/sh
# One-time setup on macOS/Linux: virtual environment, Python packages, React build, database, demo data.
set -e
cd "$(dirname "$0")/.."   # always work from the project root
[ -d .venv ] || python3 -m venv .venv
.venv/bin/python -m pip install --upgrade pip
.venv/bin/python -m pip install -r requirements.txt
(cd frontend && npm install && npm run build)
export DEBUG=1
.venv/bin/python manage.py migrate
.venv/bin/python manage.py seed_demo
echo
echo "Done. Start the app with:  DEBUG=1 .venv/bin/python manage.py runserver"
echo "Then open http://127.0.0.1:8000"
