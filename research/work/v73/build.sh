#!/bin/sh
set -eu
cd "$(dirname "$0")"
if [ "$(uname -s)" = Darwin ] && [ -d /Library/Developer/CommandLineTools/SDKs/MacOSX15.sdk ]; then
    export SDKROOT=/Library/Developer/CommandLineTools/SDKs/MacOSX15.sdk
fi
cc -O3 -std=c11 -fPIC -c rules.c -o rules.o
cc -O3 -std=c11 -fPIC -c forbidden.c -o forbidden.o
c++ -O3 -fPIC -std=c++17 -shared mate10.cpp witness73.cpp rules.o forbidden.o -o libmate10.so.tmp
mv libmate10.so.tmp libmate10.so
