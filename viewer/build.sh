#!/bin/sh
set -eu
cd "$(dirname "$0")"
python3 -B prepare.py "$@"
if [ "$(uname -s)" = Darwin ] && [ -d /Library/Developer/CommandLineTools/SDKs/MacOSX15.sdk ]; then
    export SDKROOT=/Library/Developer/CommandLineTools/SDKs/MacOSX15.sdk
fi
"${CXX:-c++}" -std=c++17 -O3 -Wall -Wextra compile.cpp -lz -o cache/compile
(cd cache && ./compile <plan.txt > compile.log 2>&1)
python3 -B bundle.py
