export user_type="test"
export test_dir="tests"
echo "$INDRA_HOME"

if [ -z "$1" ]; then
  export capture=""
else
  export capture="-s"
fi

python3 -m pytest -v --cov=models --cov-report=term $capture $test_dir
