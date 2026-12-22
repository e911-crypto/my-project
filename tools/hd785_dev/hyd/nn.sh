#!/bin/bash
. "$(dirname "$0")/env.sh"; cd "$HD785_WORK"
SC=${SC:?путь к сцене самосвала}
python3 $HERE/nearn.py $SC "$@"
