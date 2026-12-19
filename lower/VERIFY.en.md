# The 35-ply bound for Renju with Black starting on H8

[Chinese construction guide](README.md) · [Proof details](PROOF.md) · [Certificate downloads](https://github.com/pphy96826-coder/Renju/releases/tag/h9-b33-v1) · [Full replay report](data/replay.json)

**Black's shortest guaranteed win takes 35 plies in the worst case.** A ply is one stone placed by either player. Black's opening stone is ply 1, so ply 35 is Black's 18th turn.

The board is 15 × 15. Black starts on H8. Players alternate without passing or swapping colors. White wins with five or more in a row. Black wins immediately with an exact five. In the absence of an exact five, overlines, double fours and double threes are forbidden for Black. Open-three extensions are checked recursively. The result is specific to these rules and the fixed opening.

- **Upper bound.** The [Black strategy](../guide/PROOF.md) covers all 224 White second moves and all legal White continuations. It forces a legal win by ply 35. Its own extra move restrictions only narrow the set of Black moves used.
- **Lower bound.** White plays H9 and has a strategy against every legal Black move that prevents a Black win through ply 33, inclusive. Black may choose any legal point on the board. Black cannot win on ply 34 because it is White's turn.

## Replay from a fresh checkout

Use Linux or macOS with Python 3.10 or later, Python's standard lzma module, a C++17 compiler, a C11 compiler and Make. The lower-bound checker builds directly from [replay.cpp](src/replay.cpp). No GPU, neural network, private search logs or external game engine is required.

```sh
git clone --branch h9-b33-v1 --depth 1 https://github.com/pphy96826-coder/Renju.git
cd Renju
make verify JOBS=4
python3 -B lower/verify.py --download --quick
python3 -B lower/verify.py --download --jobs 4 --report lower/build/run.json
```

The first check replays the Black strategy included in Git. The quick command checks only K15, about 3.2 MB. Only the last command replays the complete White defense. Its expected final line is

```text
PASS H8 H9 through Black 33 | 118/118 representatives | 223/223 Black thirds | 75106161192 nodes
```

The 258 XZ files total 8,201,847,564 bytes. The checker streams 111,356,764,586 uncompressed bytes without storing the expanded tree. To run offline, place all XZ files in one directory, use `--cache /path/to/volumes` and omit `--download`. The default cache is `lower/build/volumes`. Reruns require a fresh report filename. Use fewer jobs if memory is limited. Branch sizes vary widely.

[manifest.json](data/manifest.json) specifies every prefix, size, stream order, digest and replay count. Its SHA-256 is `8666c72648cd5b2915e1143a21fb95bd67354cd388869c224982a6b882974549`. The checker verifies compressed and expanded digests, header, complete consumption of the bytes and all required moves. For an additional transport check, run `sha256sum -c /path/to/lower/data/SHA256SUMS` inside the volume directory. The executable digest in the [report](data/replay.json) may vary by platform and compiler. The 75,106,161,192 nodes count visits to the stored representative proofs. Unique positions, complete game histories and construction search visits have different counts.

## How the defense was built

After H8 H9, reflection about column H fixes 13 of the 223 possible Black third moves and pairs the other 210. The [coverage checker](cover.py) checks the symmetry and the partition into 118 representatives. It maps each [White fourth](data/black-thirds.csv) back to the actual board. For example, I9 receives G7 and its mirror G9 receives I7.

For each representative we selected a single White fourth and covered every one of the 221 Black fifth moves under that prefix. The 26,078 references give 21,414 tasks after canonicalizing equivalent colored boards with the same remaining horizon. Shorter-horizon strategies, move ordering, subtree reuse and attack searches suggested replies. A failed search never certifies safety. Every reused strategy must replay on the target position. Foul labels depend on the last move, which can change under transposition.

On a Black turn the proof must rule out an immediate exact five and cover every legal move. One verified White reply per move suffices. A White win ends the branch. A group of moves may share a response only if the checker certifies all of its geometric and occupancy constraints, including the effects of omitted Black stones. Exceptions require their own proof. Every step consumes a turn or is a checked reduction. See the [invariants and binary format](PROOF.md).

We replayed the original compressed histories and the independently packaged XZ streams using the same native checker. The two runs agreed on prefixes, stream digests, node counts and coverage. A Python implementation cross-checks small examples. This is a computer-assisted proof subject to the rule definitions, checker and execution environment. No proof assistant has verified the programs.

## Reconstruct a missing subtree

From the repository root, the following builds the tools, runs regressions and leaves one real gap in the K15 branch. The solver receives neither the omitted A15 proof nor the published sixth-move hint for that task.

```sh
make lower-test
cd lower
python3 -B construct.py plan --all
python3 -B construct.py seed --third K15 --omit A15 --download --dir build/hole
python3 -B construct.py solve --third K15 --no-hints --jobs 1 --rounds 3 --dir build/hole
python3 -B construct.py fold --third K15 --dir build/hole
```

The demonstration found G9 and replayed 73,121 nodes for the missing subtree. The rebuilt branch had 20,411,716 nodes. For byte-for-byte reconstruction of the published branch, use a fresh work directory, omit the `--omit A15` option and go directly from seed to fold. The original branch has 20,370,978 nodes. To search without importing certificates, start with `solve` in an empty directory. Large runs can exceed the sample budgets. The [construction instructions](README.md) also cover full search, resumption, compression and index generation.

Source code is licensed under [GPL-3.0-only](../LICENSE). Strategy data, certificates, reports and documentation are licensed under [CC BY 4.0](../LICENSES/CC-BY-4.0.txt). Credit [pphy96826-coder / Renju](https://github.com/pphy96826-coder/Renju), H8 H9 defense through Black 33, v1, and indicate changes.
