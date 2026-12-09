#!/bin/bash
# Deploys master to PythonAnywhere (PA): SSHes in, pulls and runs
# rebuild.sh there, reloads the web app through the PA API, then checks
# that the live API answers. Run it with `make deploy`, from a checkout or
# from the deploy job in .github/workflows/ci.yml.
#
# It needs:
#   - SSH access to the PA account by key. Locally that is the `pa-indras`
#     entry in ~/.ssh/config; CI sets PA_SSH_HOST and installs its key.
#   - PA_API_TOKEN, the account's API token. Locally it can be read from
#     ~/.pa_indrasnetabm_token instead.
set -euo pipefail

PA_USER="${PA_USER:-IndrasNetABM}"
PA_SSH_HOST="${PA_SSH_HOST:-pa-indras}"
PA_REPO_DIR="${PA_REPO_DIR:-indras_net}"
DOMAIN="${PA_DOMAIN:-$PA_USER.pythonanywhere.com}"
API_URL="https://www.pythonanywhere.com/api/v0/user/$PA_USER"
SITE_URL="https://$(echo "$DOMAIN" | tr '[:upper:]' '[:lower:]')"
TOKEN_FILE="$HOME/.pa_indrasnetabm_token"

if [ -z "${PA_API_TOKEN:-}" ] && [ -r "$TOKEN_FILE" ]
then
    PA_API_TOKEN="$(cat "$TOKEN_FILE")"
fi
if [ -z "${PA_API_TOKEN:-}" ]
then
    echo "PA_API_TOKEN must be set (or saved in $TOKEN_FILE)."
    exit 1
fi

echo "Updating the code on $PA_SSH_HOST."
ssh -o BatchMode=yes "$PA_SSH_HOST" \
    "cd ~/$PA_REPO_DIR && git pull --ff-only origin master && ./rebuild.sh"

echo "Reloading $DOMAIN."
curl --fail --silent --show-error -X POST \
    -H "Authorization: Token $PA_API_TOKEN" \
    "$API_URL/webapps/$DOMAIN/reload/"
echo

# The first requests after a reload can still reach the old workers:
echo "Checking $SITE_URL/models."
for attempt in $(seq 1 10)
do
    if curl --fail --silent "$SITE_URL/models?active=true" \
        | grep -q modelID
    then
        echo "The API is up."
        exit 0
    fi
    sleep 3
done
echo "The API did not answer after the reload."
exit 1
