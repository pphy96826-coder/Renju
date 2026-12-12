#!/bin/sh
set -eu
cd "$(dirname "$0")"
"${NVCC:-nvcc}" -O3 -std=c++17 -arch="${ARCH:-sm_80}" -Xcompiler=-fPIC --shared replyscan74.cu -o libreplyscan74.so
