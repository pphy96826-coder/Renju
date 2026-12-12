#!/bin/sh
set -eu
cd "$(dirname "$0")"
src=../../../v73
if [ "$(uname -s)" = Darwin ] && [ -d /Library/Developer/CommandLineTools/SDKs/MacOSX15.sdk ]; then
    export SDKROOT=/Library/Developer/CommandLineTools/SDKs/MacOSX15.sdk
fi
tmp=$(mktemp -d .build.XXXXXX)
trap 'rm -rf "$tmp"' EXIT
for source in rules forbidden; do
    "${CC:-cc}" -O3 -std=c11 -fPIC -c "$src/$source.c" -o "$tmp/$source.o"
done
sed 's/bound>19/bound>33/g' ../../quiet78/quiet.cpp > "$tmp/long.cpp"
"${CXX:-c++}" -O3 -std=c++17 -fPIC -shared -I../../quiet78 "$tmp/long.cpp" "$tmp/rules.o" "$tmp/forbidden.o" -o "$tmp/long78.so"
mv "$tmp/long78.so" long78.so
