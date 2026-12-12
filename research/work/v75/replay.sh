#!/bin/sh
set -eu
cd "$(dirname "$0")"
sh build.sh
export RENJU_RULES75="$PWD/cover75.so"
python3 -B -m transfer.check
(cd kill && python3 -B test_kill.py)
(cd cost && python3 -B test_cost.py)
python3 -B test_pipeline.py
python3 -B test_controller.py
python3 -Bu audit.py -j "${1:-4}"
python3 -B frontier.py
