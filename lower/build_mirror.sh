#!/bin/sh
# SPDX-License-Identifier: GPL-3.0-only
set -eu
cd "$(dirname "$0")"
if [ "$(uname -s)" = Darwin ] && [ -d /Library/Developer/CommandLineTools/SDKs/MacOSX15.sdk ];then
    export SDKROOT=/Library/Developer/CommandLineTools/SDKs/MacOSX15.sdk
fi
if [ ! -e build/rules.o ];then sh build.sh;fi
python3 live/make_stages.py
python3 live/offset.py
bits="${H35_MIRROR_BITS:-19}"
suffix="${H35_MIRROR_SUFFIX:-}"
for unit in export_offset mirror;do
    "${CXX:-c++}" -std=c++17 -O3 -Wall -Wextra "-DH35_MIRROR_BITS=$bits" -Isrc build/"$unit".cpp build/rules.o build/forbidden.o -o build/"$unit$suffix".next
    mv build/"$unit$suffix".next build/"$unit$suffix"
done
