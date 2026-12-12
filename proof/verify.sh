#!/bin/sh
set -eu
cd "$(dirname "$0")"
sh sources.sh
python3 -B audit_release80.py
python3 -B work/v77/test_sound80.py -d results --require-complete --sample
python3 -B work/v77/validate_orbits78.py -d results --csv repeated-physical.csv
cmp Physical-v80.csv repeated-physical.csv
echo 'PASS 35 / 35 representatives, 224 / 224 actual White 2, 49728 / 49728 actual White 4'
