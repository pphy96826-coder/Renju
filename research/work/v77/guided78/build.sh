#!/bin/sh
set -eu
cd "$(dirname "$0")"
if test -d /Library/Developer/CommandLineTools/SDKs/MacOSX15.sdk; then
    export SDKROOT=/Library/Developer/CommandLineTools/SDKs/MacOSX15.sdk
fi
c++ -O3 -std=c++17 -fPIC -shared policy.cpp -o policy.so
