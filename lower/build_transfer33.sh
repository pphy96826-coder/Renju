#!/bin/sh
# SPDX-License-Identifier: GPL-3.0-only
set -eu
cd "$(dirname "$0")"
if [ "$(uname -s)" = Darwin ] && [ -d /Library/Developer/CommandLineTools/SDKs/MacOSX15.sdk ]; then
    export SDKROOT=/Library/Developer/CommandLineTools/SDKs/MacOSX15.sdk
fi
mkdir -p build
tmp=$(mktemp -d build/.transfer.XXXXXX)
trap 'rm -rf "$tmp"' EXIT
for s in rules forbidden; do
    "${CC:-cc}" -std=c11 -O3 -fPIC -c "src/$s.c" -o "$tmp/$s.o"
done
"${CXX:-c++}" -std=c++17 -fPIC -O3 -Wall -Wextra -shared src/transfer33.cpp "$tmp/rules.o" "$tmp/forbidden.o" -o "$tmp/transfer33.so"
mv "$tmp/transfer33.so" build/transfer33.so
