set -eu
here=$(cd "$(dirname "$0")" && pwd)
cd "$1/src"
export TMPDIR="$here/.."
g++ -std=c++17 -O3 -march=native -Wno-return-type -ffunction-sections -fdata-sections -Wl,--gc-sections -I. "$here/discover.cpp" $(find objects -name '*.o' ! -name 'check_graph.cpp.o'|sort) rules.o forbidden.o -pthread -lz -o "$here/../discover.part"
mv "$here/../discover.part" "$here/../discover"
sha256sum rules.o forbidden.o course_body.hpp rules.c forbidden.c verify.cpp objects/*.o > "$here/../input.sha256"
sha256sum "$here/../discover"
