#!/bin/sh
set -eu
cd "$(dirname "$0")"
if [ -d /Library/Developer/CommandLineTools/SDKs/MacOSX15.sdk ]; then
    export SDKROOT=/Library/Developer/CommandLineTools/SDKs/MacOSX15.sdk
fi
# Only for preflight of unsplit upper candidates. Release requires normal replay after cut.
sed 's/d>19/d>33/' ../../fastverify78/replay.cpp | c++ -O3 -std=c++17 -shared -fPIC -x c++ - -o preflight.so
