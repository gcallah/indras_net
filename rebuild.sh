#!/bin/bash
# This runs on the production server (started by deploy.sh): installs
# needed packages and restarts the server. deploy.sh has already pulled
# the new code and passes API_TOKEN, the PythonAnywhere API token.
set -e

export RELOAD=pa_reload_webapp.py

if [ -z "$API_TOKEN" ]
then
    echo "API_TOKEN must be set."
    exit 1
fi

# activate our virtual env:
source /home/IndraABM/.virtualenvs/indra-virtualenv/bin/activate
# install all of our packages:
pip install -r requirements.txt
echo "Going to reboot the webserver"
API_TOKEN=$API_TOKEN $RELOAD IndraABM.pythonanywhere.com
touch reboot
