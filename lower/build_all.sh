#!/bin/sh
# SPDX-License-Identifier: GPL-3.0-only
# The public replay command does not need any of these search dependencies.
set -eu
cd "$(dirname "$0")"
export PYTHONDONTWRITEBYTECODE=1
sh build.sh --baseline
sh build_stages.sh
sh build_mirror.sh
sh build_index.sh
sh build_transfer33.sh
sh build_bounds33.sh
sh build_bounds33.sh separate
# Old experiments used different names for versions of the same solver.
# Run their regression tests on the published combined implementation.
for name in dual ideas mapped planes mirror_paired; do
    cp build/mirror "build/$name"
done
for version in v73 v75; do
    mkdir -p "build/upper/$version"
    cp -R "../proof/work/$version/." "build/upper/$version/"
done
sh build/upper/v75/kill/build.sh
python3 -B prepare_book.py
