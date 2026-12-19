#!/usr/bin/env python3
"""Construct H8 H9 defensive certificates. Only independent replay can close a branch.
Run in lower/. See README.md for search and storage requirements.
SPDX-License-Identifier: GPL-3.0-only
"""
import argparse
import csv
import json
from pathlib import Path
from types import SimpleNamespace
import time

from cover import combine
from defense import (Replay, Worker, accept, accept_blocks, atomic, cell, encode,
                     need, parsed, raw)
from h9_advance import Search, fixed_h9, kid
from h9_fold_stream import fold_checked
from h9_six import FIELDS
from queue33 import ident, rows
from verify import MANIFEST, frames, layout

ROOTS = Path("data/openings.txt")
SIX = Path("data/white-six.csv")
CHECK = Path("build/replay")
SOLVER = "build/mirror"


def write(path, value):
    atomic(path, (json.dumps(value, indent=2, sort_keys=True) + "\n").encode())


def openings():
    roots = [parsed(s) for s in ROOTS.read_text().splitlines()]
    need(len(roots) == 118, "missing representative")
    answers = combine([dict(history=encode(q), end=33) for q in roots], "H9", 33)
    if MANIFEST.is_file():
        official = json.loads(MANIFEST.read_bytes())
        layout(official)
        need(answers == official["answers"] and
             set(roots) == {parsed(r["history"]) for r in official["parts"]},
             "the construction inputs and the release differ")
    return roots


def heads(roots, fifth=None):
    """B5 cannot yet win or be forbidden. Still check each prefix literally."""
    unique = {}
    for q in roots:
        for b in range(225):
            if b in q or (fifth and cell(b) != fifth):
                continue
            h = q + (b,)
            need(fixed_h9(h), "illegal queue entry " + encode(h))
            unique.setdefault(kid(h), h)
    need(unique, "no matching Black fifth")
    return list(unique.values())


def index_rows(roots):
    selected = {cell(q[2]): q for q in roots}
    result = {}
    with SIX.open(newline="") as f:
        reader = csv.DictReader(f)
        need(tuple(reader.fieldnames) == FIELDS, "wrong index format")
        for row in reader:
            if row["black3"] not in selected:
                continue
            q = selected[row["black3"]]
            b, w = parsed(row["black5"] + " " + row["white6"])
            h = q + (b,)
            need(row["white4"] == cell(q[3]) and len(set(h + (w,))) == 6 and
                 h not in result, "bad B5 index entry")
            result[h] = (w, int(row["nodes"]), int(row["begin"]), int(row["end"]))
    need(len(result) == 221 * len(roots), "incomplete B5 index")
    return result


def demo(folder):
    q = parsed("H8 H9 O15 G9 A1")
    with Worker(33, 500000, 40, SOLVER) as engine, Replay(cross=True) as checker:
        record, data = engine.search(q)
        need(data is not None, "no witness within the demo budget")
        row = accept(record, data, checker, q, folder / "proofs")
        write(folder / "demo.json", row)
        print("PARTIAL PASS", encode(q), row["reply"], row["verified_nodes"],
              "nodes. One fifth, checked independently in C++ and Python.")


def queue(folder, work):
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / "targets.txt"
    body = "".join(encode(h) + "\n" for h in work).encode()
    if path.exists():
        need(path.read_bytes() == body, "queue changed. Choose a fresh --dir")
    else:
        atomic(path, body)
    return path


def solve(a, folder, roots, work, path):
    prior = None
    if not a.no_hints and SIX.exists():
        index = index_rows(roots)
        prior = folder / "prior.json"
        # These decisions cost no search time to read, but carry no proof.
        write(prior, {encode(h): [dict(kind="CANDIDATE", through=33,
                                      white=cell(index[h][0]))] for h in work})
    d = folder / "runs"
    d.mkdir(exist_ok=True)
    config = SimpleNamespace(d=d, local=True, out=folder, targets=path,
        all_thirds=True, rank_optional=True, archive_plan=None, omit=[], include=[],
        prior=prior, seconds=a.seconds, rounds=a.rounds, reserve=a.reserve_gib << 30,
        host_volume=folder, checked_dir=None, label="r" + str(time.time_ns()),
        exe=SOLVER, rapfi=a.rapfi or Path("build/pbrain-rapfi"), dry=False,
        stream=False, resend=False, jobs=a.jobs)
    search = Search(config)
    search.run()
    count = len(search.published)
    if count == len(work):
        write(folder / "status.json", dict(through=33, ready=count, goals=len(work),
              selected_leaves=0, remaining={}, frontier={}, stamp=time.time()))
    hint = ("One fifth only." if a.fifth else "Run fold to replay complete parents.") if count == len(work) else "Incomplete. Resume with the same queue."
    print(f"Checked B5 positions {count}/{len(work)}.", hint)
    return count == len(work)


class Reader:
    """One forward-only view of the checked XZ payload, even across volume boundaries."""
    def __init__(self, blocks):
        self.blocks = iter(blocks)
        self.chunk = b""
        self.pos = 0

    def take(self, n):
        need(n >= 0, "decreasing extraction offsets")
        while n:
            if not self.chunk:
                self.chunk = next(self.blocks, b"")
                need(self.chunk, "unexpected end of proof")
            part, self.chunk = self.chunk[:n], self.chunk[n:]
            n -= len(part)
            self.pos += len(part)
            yield part

    def exact(self, expected):
        need(b"".join(self.take(len(expected))) == expected, "incorrect proof offset or move")

    def finish(self):
        # Read past the last emitted chunk to trigger both final digest checks.
        need(not self.chunk and next(self.blocks, None) is None, "unused certificate bytes")


def seed(a, root, folder):
    """Recreate a single parent's B5 witness pool, optionally leaving a real hole."""
    m = json.loads(MANIFEST.read_bytes())
    parent = layout(m)[cell(root[2])]
    index = index_rows([root])
    reader = Reader(frames(parent, a.cache, a.download))
    reader.exact(raw(33, root, b"") + b"\xff")
    wanted = {kid(h) for h in heads([root])}
    skip = set()
    for point in a.omit:
        h = root + parsed(point)
        need(len(h) == 5 and h in index, "invalid --omit")
        skip.add(kid(h))
    seen, saved = set(), []
    log = folder / "confirmed.jsonl"
    need(not log.exists() and not (folder / "input.json").exists(), "seed a fresh directory")
    with Replay() as judge:
        for h, (w, n, start, end) in sorted(index.items(), key=lambda item: item[1][2]):
            reader.exact(bytes([w]))
            need(reader.pos == start and end > start, "invalid index extent")
            k = kid(h)
            data = reader.take(end - start)
            if k in seen or k in skip:
                for _ in data:
                    pass
                continue
            rec = dict(through=33, head=encode(h), reply=cell(w))
            rec = accept_blocks(rec, h + (w,), end - start, data, judge, folder / "proofs")
            need(rec["result"] == "SAFE" and rec["verified_nodes"] == n > 0, "bad child")
            saved.append(rec)
            seen.add(k)
    reader.finish()
    need(seen == wanted - skip, "incomplete extraction")
    atomic(log, "".join(json.dumps(x) + "\n" for x in saved).encode())
    print(f"Restored {len(saved)} checked B5 positions. Remaining {len(skip)}.")

def fold(folder, roots, work):
    allowed = set(work)
    have, sizes = {}, {}
    for rec in rows(folder / "confirmed.jsonl"):
        h = parsed(rec["head"])
        w = parsed(rec["reply"])
        need(h in allowed and len(w) == 1 and w[0] not in h and rec["result"] == "SAFE"
             and rec["through"] == 33 and rec["verified_nodes"] > 0, "foreign child")
        source = h + w
        sha = rec["sha256"]
        proof = Path(rec["certificate"])
        need(proof.is_file() and proof.name == sha + ".bin.gz", "missing child proof")
        key = ident(h)
        need(key not in have, "duplicate evidence")
        have[key] = (None, source, (None, source, proof, sha))
        sizes[sha] = rec["body_bytes"]
    missing = [h for h in work if ident(h) not in have]
    if missing:
        print("INCOMPLETE", len(missing), "unsolved. First", encode(missing[0]))
        return False
    records = []
    with Replay() as checker:
        for q in roots:
            r = fold_checked(q, have, sizes, checker, folder / "parents")
            need(r["result"] == "SAFE" and r["verified_nodes"] > 0 and
                 r["head"] == encode(q), "invalid assembled parent")
            records.append(dict(history=r["head"], end=33, file=r["certificate"],
                                sha256=r["sha256"], verified_nodes=r["verified_nodes"]))
            print("REPLAYED", encode(q), r["verified_nodes"], flush=True)
    full = len(records) == 118
    result = dict(full=full, through=33, after="H8 H9", parts=records,
                  verified_nodes=sum(r["verified_nodes"] for r in records))
    if full:
        result["answers"] = combine(records, "H9", 33)
        need(len(result["answers"]) == 223, "missing Black third")
    write(folder / "replayed.json", result)
    print("FULL PASS 118/118 223/223" if full else "PARTIAL PASS. One Black third only.")
    return True


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("action", choices=("demo", "plan", "seed", "solve", "fold"))
    which = p.add_mutually_exclusive_group()
    which.add_argument("--third", type=str.upper, help="stored Black third, e.g. O15")
    which.add_argument("--all", action="store_true", help="all 118 representatives")
    p.add_argument("--fifth", type=str.upper, help="restrict plan or solve to one Black fifth")
    p.add_argument("--dir", type=Path, help="workspace, held fixed on resume")
    p.add_argument("--jobs", type=int, default=2)
    p.add_argument("--seconds", type=int, default=1800, help="soft budget checked between waves")
    p.add_argument("--rounds", type=int, default=10, help="waves in this invocation")
    p.add_argument("--reserve-gib", type=int, default=4)
    p.add_argument("--rapfi", type=Path, help="optional external ranking engine")
    p.add_argument("--no-hints", action="store_true", help="ignore the published White sixth choices")
    p.add_argument("--cache", type=Path, default=Path("build/volumes"), help="seed only")
    p.add_argument("--download", action="store_true", help="retrieve missing seed volumes")
    p.add_argument("--omit", type=str.upper, action="append", default=[], help="B5 to withhold during seed")
    a = p.parse_args()
    need(ROOTS.is_file(), "run in the lower/ directory")
    need(1 <= a.jobs <= 64 and min(a.seconds, a.rounds) > 0 and a.reserve_gib >= 0,
         "invalid search budget")
    need(a.action == "seed" or not (a.omit or a.download), "seed options used outside seed")
    if a.action == "demo":
        need(not (a.all or a.third or a.fifth), "demo is a fixed example")
        demo(a.dir or Path("build/demo"))
        return 0
    need(a.third or a.all, "specify --third or --all")
    need(not a.fifth or (a.third and a.action in ("plan", "solve")), "unsupported --fifth")
    need(not a.rapfi or a.rapfi.is_file(), "ranking engine does not exist")
    roots = [q for q in openings() if a.all or cell(q[2]) == a.third]
    need(roots, "select a stored representative from data/openings.txt")
    work = heads(roots, a.fifth)
    label = (a.third or "all") + ("-" + a.fifth if a.fifth else "")
    folder = a.dir or Path("build/construct") / label
    path = queue(folder, work)
    print("Stored roots", len(roots), "B5 references", 1 if a.fifth else len(roots) * 221,
          "distinct goals", len(work), "in", path, flush=True)
    if a.action == "plan":
        return 0
    if a.action == "seed":
        need(a.third, "seed requires a single stored --third")
        seed(a, roots[0], folder)
        return 0
    if a.action == "solve":
        return 0 if solve(a, folder, roots, work, path) else 2
    return 0 if fold(folder, roots, work) else 2


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (ValueError, OSError, KeyError) as exc:
        raise SystemExit(f"FAILED: {exc}")
