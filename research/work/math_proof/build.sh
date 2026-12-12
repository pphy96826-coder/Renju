#!/bin/sh
set -eu
cd "$(dirname "$0")"
if [ "$(uname -s)" = Darwin ] && [ -d /Library/Developer/CommandLineTools/SDKs/MacOSX15.sdk ]; then
    export SDKROOT=/Library/Developer/CommandLineTools/SDKs/MacOSX15.sdk
fi
R=../v73
cc -O3 -std=c11 -Wall -fPIC -shared -I"$R" cover.c "$R/rules.c" "$R/forbidden.c" -o libcover.so
