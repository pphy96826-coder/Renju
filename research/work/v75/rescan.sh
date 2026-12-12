#!/bin/sh
# Fresh runs replace intermediate results. Use a separate copy of the release.
set -eu
cd "$(dirname "$0")"
n=${1:-4}
sh build.sh
export RENJU_RULES75="$PWD/cover75.so"
python3 -Bu scan.py -j "$n"
python3 -Bu ledger.py
python3 -Bu bridge.py "$n"
python3 -Bu pilot.py "$n"
python3 -Bu controller.py offers
python3 -Bu controller.py "$n"
python3 -Bu sweep.py "$n"
python3 -Bu deepen.py "$n"
python3 -Bu paired.py "$n"
python3 -Bu audit.py -j "$n"
python3 -B frontier.py
