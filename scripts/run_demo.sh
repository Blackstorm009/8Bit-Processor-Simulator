#!/usr/bin/env bash
# Scripted demo: runs the unit tests, then starts the Streamlit app.
# Usage (from the project root):  bash scripts/run_demo.sh
set -e

cd "$(dirname "$0")/.."

# This project uses the Windows Python launcher, which is where Streamlit is installed.
PY="py.exe"

echo "== Step 1: running the test suite =="
"$PY" -m unittest

echo ""
echo "== Step 2: starting the simulator at http://localhost:8501 =="
"$PY" -m streamlit run app.py