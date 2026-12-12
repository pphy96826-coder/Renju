#!/bin/sh
set -eu
cd "$(dirname "$0")"
if [ "$(uname -s)" = Darwin ] && [ -d /Library/Developer/CommandLineTools/SDKs/MacOSX15.sdk ]; then
 export SDKROOT=/Library/Developer/CommandLineTools/SDKs/MacOSX15.sdk
fi
R="${RULE_DIR:-../../v73}"
cc -O3 -std=c11 -Wall -Wextra -fPIC -shared -I"$R" replay.c "$R/rules.c" "$R/forbidden.c" -o "libreplay75.so.$$"
mv "libreplay75.so.$$" libreplay75.so
