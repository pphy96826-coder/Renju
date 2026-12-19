#!/bin/sh
set -eu
cd "$(dirname "$0")"
if [ "$(uname -s)" = Darwin ] && [ -d /Library/Developer/CommandLineTools/SDKs/MacOSX15.sdk ]; then
    export SDKROOT=/Library/Developer/CommandLineTools/SDKs/MacOSX15.sdk
fi
mkdir -p build
for file in rules forbidden; do
    "${CC:-cc}" -std=c11 -O3 -c "src/$file.c" -o "build/$file.o"
done
"${CXX:-c++}" -std=c++17 -Wall -Wextra -O3 src/hold.cpp build/rules.o build/forbidden.o -o build/hold
"${CXX:-c++}" -std=c++17 -Wall -Wextra -O3 src/replay.cpp -o build/replay

if [ "${1-}" = "--baseline" ]; then
    "${CXX:-c++}" -std=c++17 -Wall -Wextra -O3 -Isrc baseline/hold.cpp build/rules.o build/forbidden.o -o build/holdd
fi
