#!/bin/sh
set -eu
cd "$(dirname "$0")"
if [ "$(uname -s)" = Darwin ] && [ -d /Library/Developer/CommandLineTools/SDKs/MacOSX15.sdk ]; then
    export SDKROOT=/Library/Developer/CommandLineTools/SDKs/MacOSX15.sdk
fi
tmp=$(mktemp -d .build.XXXXXX)
trap 'rm -rf "$tmp"' EXIT
"${CXX:-c++}" -O3 -std=c++17 -Wall -Wextra -Werror -fPIC -shared replay.cpp -o "$tmp/replay78.so"
mv "$tmp/replay78.so" replay78.so
