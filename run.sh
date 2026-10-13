#!/usr/bin/env bash
set -e
cd "$(dirname "$0")"
python -m pip install -r requirements.txt
python clean_data.py || echo "Audit step skipped"
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000
