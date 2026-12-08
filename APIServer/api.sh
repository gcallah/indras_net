#!/bin/bash
# This shell script runs the Indra API server.
# It uses the project virtual environment (.venv, built by `make venv`)
# if there is one, and sets INDRA_HOME and PYTHONPATH if they are unset.
# The user_type env var is needed to make user interactions within
# Indra behave properly.
cd "$(dirname "$0")"
repo_root="$(cd .. && pwd)"

if [ -f "$repo_root/.venv/bin/activate" ]
then
    source "$repo_root/.venv/bin/activate"
fi

export INDRA_HOME="${INDRA_HOME:-$repo_root}"
export PYTHONPATH="${PYTHONPATH:-$repo_root}"
export repo_loc="https://github.com/gcallah/indras_net/blob/master/"
export user_type="api"
export FLASK_ENV=development
FLASK_APP=api_endpoints flask run --host=127.0.0.1 --port=8000
