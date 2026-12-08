#!/bin/bash
# This shell script runs the Indra API server.
# It uses the project virtual environment (.venv, built by `make venv`)
# if there is one, and points INDRA_HOME and PYTHONPATH at this checkout,
# whatever they were set to before.
# The user_type env var is needed to make user interactions within
# Indra behave properly.
cd "$(dirname "$0")"
repo_root="$(cd .. && pwd)"

if [ -f "$repo_root/.venv/bin/activate" ]
then
    source "$repo_root/.venv/bin/activate"
fi

export INDRA_HOME="$repo_root"
export PYTHONPATH="$repo_root${PYTHONPATH:+:$PYTHONPATH}"
export repo_loc="https://github.com/gcallah/indras_net/blob/master/"
export user_type="api"
export FLASK_ENV=development
# PORT picks the port (default 8000), e.g. `make api PORT=8001`.
FLASK_APP=api_endpoints flask run --host=127.0.0.1 --port="${PORT:-8000}"
