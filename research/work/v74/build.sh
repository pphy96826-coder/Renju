#!/bin/sh
set -eu
cd "$(dirname "$0")"
if [ "$(uname -s)" = Darwin ] && [ -d /Library/Developer/CommandLineTools/SDKs/MacOSX15.sdk ]; then
    export SDKROOT=/Library/Developer/CommandLineTools/SDKs/MacOSX15.sdk
fi
case "${1:-cpu}" in
  cpu) "${CXX:-c++}" -O3 -std=c++17 -Wall -Wextra -fPIC -shared tactical74.cpp -o cpu74.so ;;
  cuda) "${NVCC:-nvcc}" -x cu -O3 -std=c++17 -arch="${ARCH:-sm_80}" -Xcompiler=-fPIC --shared tactical74.cpp -o cuda74.so ;;
  *) echo 'bash build.sh cpu | cuda' >&2; exit 2 ;;
esac
