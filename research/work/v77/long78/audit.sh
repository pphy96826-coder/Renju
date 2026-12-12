#!/bin/bash
set -eu
cd "$(dirname "$0")"/..
if [ -e "results/claim78$1.json.gz" ];then
 python3 -Bu -m long78.split "results/claim78$1.json.gz" "results/cut78$1.json.gz"
 python3 -Bu prune.py "results/cut78$1.json.gz" "results/proof78$1.json.gz"
 python3 -Bu verify77.py "results/proof78$1.json.gz" -j "${2:-100}" --strict -o "results/audit78$1.json"
fi
