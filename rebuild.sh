#!/bin/bash
# Runs on PythonAnywhere, started by deploy.sh after it pulls the new code:
# installs any new or updated packages into the web app's virtualenv.
# (deploy.sh reloads the web app afterwards, through the PA API.)
set -euo pipefail

VENV="${VENV:-$HOME/.virtualenvs/indras}"

cd "$(dirname "$0")"
"$VENV/bin/pip" install --quiet -r requirements.txt
echo "Packages are up to date."
