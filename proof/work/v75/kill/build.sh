#!/bin/sh
set -eu
cd "$(dirname "$0")"
src=../../v73
if [ "$(uname -s)" = Darwin ] && [ -d /Library/Developer/CommandLineTools/SDKs/MacOSX15.sdk ]; then
    export SDKROOT=/Library/Developer/CommandLineTools/SDKs/MacOSX15.sdk
fi
tmp=$(mktemp -d .build.XXXXXX)
trap 'rm -rf "$tmp"' EXIT
for source in rules forbidden; do
    "${CC:-cc}" -O3 -std=c11 -fPIC -c "$src/$source.c" -o "$tmp/$source.o"
done
"${CXX:-c++}" -O3 -std=c++17 -fPIC -shared search.cpp replay.cpp "$tmp/rules.o" "$tmp/forbidden.o" -o "$tmp/kill75.so"
mv "$tmp/kill75.so" kill75.so
