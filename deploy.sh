#!/bin/bash
# Deploys a new version to PythonAnywhere: SSHes in and runs rebuild.sh there.
# Run by the deploy job in .github/workflows/ci.yml, which supplies:
#   SSHPASS       PythonAnywhere account password (read by sshpass -e)
#   PA_API_TOKEN  PythonAnywhere API token (used by rebuild.sh to reload)
set -e

export project_name=IndraABM

if [ -z "$SSHPASS" ] || [ -z "$PA_API_TOKEN" ]
then
    echo "SSHPASS and PA_API_TOKEN must be set."
    exit 1
fi

echo "SSHing to PythonAnywhere."
sshpass -e ssh -o "StrictHostKeyChecking no" $project_name@ssh.pythonanywhere.com << EOF
    set -e
    cd ~/$project_name
    git pull origin master
    API_TOKEN=$PA_API_TOKEN ~/$project_name/rebuild.sh
EOF
