export user_type="test"
export test_dir="tests"

if [ -z "$1" ]
then
    export capture=""
else
    export capture="-s"
fi

echo "INDRA_HOME: $INDRA_HOME"
python3 -m pytest -v --cov=APIServer --cov-report=term $capture $test_dir

