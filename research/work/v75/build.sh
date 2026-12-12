#!/bin/sh
set -eu
cd "$(dirname "$0")"
if [ "$(uname -s)" = Darwin ] && [ -d /Library/Developer/CommandLineTools/SDKs/MacOSX15.sdk ];then
 export SDKROOT=/Library/Developer/CommandLineTools/SDKs/MacOSX15.sdk
fi
v=../v73
cc -O3 -std=c11 -fPIC -shared -I"$v" testline.c "$v/rules.c" "$v/forbidden.c" -o cover75.so.tmp
mv cover75.so.tmp cover75.so
sh kill/build.sh
sh transfer/build.sh
