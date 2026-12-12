#!/bin/sh
set -eu
cd "$(dirname "$0")"
n=${1:-4}
sh ../v75/kill/build.sh
python3 -B test76.py
python3 -Bu verify76.py -j "$n"
python3 -Bu cross76.py "$n"
python3 -B update76.py
python3 -B viewer.py
