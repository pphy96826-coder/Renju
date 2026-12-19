#!/bin/sh
# SPDX-License-Identifier: GPL-3.0-only
set -eu
cd "$(dirname "$0")"
if [ "$(uname -s)" = Darwin ] && [ -d /Library/Developer/CommandLineTools/SDKs/MacOSX15.sdk ]; then
    export SDKROOT=/Library/Developer/CommandLineTools/SDKs/MacOSX15.sdk
fi
mkdir -p build
tmp=$(mktemp -d build/.bound.XXXXXX)
trap 'rm -rf "$tmp"' EXIT
case "${1:-joint}" in
    joint) referee=forbidden; exe=bounds33 ;;
    separate) referee=separate; exe=bounds33_separate ;;
    *) echo 'Expected joint or separate' >&2; exit 2 ;;
esac
for source in rules "$referee"; do
    "${CC:-cc}" -std=c11 -O3 -c "src/$source.c" -o "$tmp/$source.o"
done
"${CXX:-c++}" -O3 -std=c++17 -pthread -Wall -Wextra src/bounds33.cpp "$tmp/rules.o" "$tmp/$referee.o" -o "$tmp/bounds33"
mv "$tmp/bounds33" "build/$exe"
