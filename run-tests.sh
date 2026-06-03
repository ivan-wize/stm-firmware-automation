#!/bin/bash
#
# Set up a virtual environment, run the unit tests, then run a regression plan
# against the bundled Sprout simulator and emit Markdown + JUnit reports.
#
# Optional TestRail upload: export TESTRAIL_HOST / TESTRAIL_USER /
# TESTRAIL_API_KEY / TESTRAIL_PROJECT_ID and pass --testrail (see README).
#
set -euo pipefail

echo "-------------------------------------------------------------"
echo " fwtest - setup"
echo "-------------------------------------------------------------"

if ! command -v python3 &>/dev/null; then
    echo "python3 is required." >&2
    exit 1
fi

if [ ! -d "venv" ]; then
    python3 -m venv venv
fi
# shellcheck disable=SC1091
source venv/bin/activate

pip install --quiet --upgrade pip
pip install --quiet -e ".[test]"

echo "-------------------------------------------------------------"
echo " Unit tests (framework + simulator)"
echo "-------------------------------------------------------------"
pytest -q --cov=fwtest --cov-fail-under=90

echo "-------------------------------------------------------------"
echo " Regression run against the Sprout simulator"
echo "-------------------------------------------------------------"
mkdir -p reports
python -m fwtest run \
    --device sprout \
    --plan testplans/sprout.json \
    --dynamic \
    --report reports/report.md \
    --junit reports/junit.xml \
    "$@"

echo
echo "Reports written to reports/report.md and reports/junit.xml"
