#!/bin/sh
set -eu
cd "$(dirname "$0")"
if [ "$(uname -s)" = Darwin ] && [ -d /Library/Developer/CommandLineTools/SDKs/MacOSX15.sdk ]; then
    export SDKROOT=/Library/Developer/CommandLineTools/SDKs/MacOSX15.sdk
fi
if [ ! -e build/rules.o ];then sh build.sh;fi
target=${1:-build/advance}
python3 live/make_stages.py
"${CXX:-c++}" -std=c++17 -Wall -Wextra -O3 -Isrc build/advance.cpp build/rules.o build/forbidden.o -o "$target.next"
mv "$target.next" "$target"
