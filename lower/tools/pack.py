#!/usr/bin/env python3
"""Losslessly split H35c histories into independently downloadable XZ streams.
A packing receipt is not a proof. Only verify.py can check the assembled strategy.
SPDX-License-Identifier: GPL-3.0-only
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import gzip
import hashlib
import json
import lzma
import os
from pathlib import Path
import re
import shutil
import tempfile
import time

BLOCK = 1 << 20
CELL = re.compile(r"[A-O](?:[1-9]|1[0-5])\Z")


def check(condition, reason):
    if not condition:
        raise ValueError(reason)


def file_sha(path):
    result = hashlib.sha256()
    with path.open("rb") as src:
        for chunk in iter(lambda: src.read(BLOCK), b""):
            result.update(chunk)
    return result.hexdigest()


def cell(s):
    check(CELL.fullmatch(s), "bad coordinate")
    return 15 * (15 - int(s[1:])) + ord(s[0]) - 65


def atomic_json(path, value):
    tmp = path.with_suffix(".tmp")
    with tmp.open("w", encoding="utf-8") as dst:
        json.dump(value, dst, indent=2, sort_keys=True)
        dst.write("\n")
        dst.flush()
        os.fsync(dst.fileno())
    tmp.replace(path)


def encode(source, final, size, digest, preset):
    """One XZ stream, one immutable name derived from the uncompressed bytes."""
    scratch = final.with_suffix(".part")
    try:
        codec = lzma.LZMACompressor(format=lzma.FORMAT_XZ, check=lzma.CHECK_CRC64, preset=preset)
        sha = hashlib.sha256()
        with scratch.open("xb") as dst:
            source.seek(0)
            for buf in iter(lambda: source.read(BLOCK), b""):
                encoded = codec.compress(buf)
                sha.update(encoded)
                dst.write(encoded)
            last = codec.flush()
            dst.write(last)
            sha.update(last)
            dst.flush()
            os.fsync(dst.fileno())
        check(source.tell() == size, "temporary block size changed")
        check(scratch.stat().st_size < 2**31, "archive is too large")
        if final.exists():
            check(file_sha(final) == sha.hexdigest(), "existing asset differs")
            scratch.unlink()
        else:
            scratch.replace(final)
        rec = dict(name=final.name, size=final.stat().st_size, sha256=sha.hexdigest(),
                   raw_size=size, raw_sha256=digest)
        print("PACKED", final.name, size, rec["size"], flush=True)
        return rec
    finally:
        source.close()


def pack(row, args, pool):
    q = row["history"].split()
    check(len(q) == len(set(q)) == 4 and q[:2] == ["H8", "H9"], "wrong root")
    check(row["end"] == 33 and row["verified_nodes"] > 0, "unverified record")
    check(re.fullmatch("[0-9a-f]{64}", row["sha256"]), "bad digest")
    header = ("H35c 33 4 " + " ".join(str(cell(s)) for s in q) + "\n").encode()
    receipt = args.output / "receipts" / (q[2] + ".json")
    identity = {k: row[k] for k in ("history", "end", "sha256", "verified_nodes")}
    if receipt.exists():
        previous = json.loads(receipt.read_bytes())
        check(all(previous[k] == v for k, v in identity.items()), "root changed")
        for item in previous["volumes"]:
            path = args.output / Path(item["name"]).name
            check(path.stat().st_size == item["size"] and file_sha(path) == item["sha256"],
                  "corrupt existing volume")
        return previous
    raw = hashlib.sha256()
    tasks, size = [], 0
    with gzip.open(row["file"], "rb") as src:
        check(src.peek(256).startswith(header), f"unexpected header for {q[2]}")
        while True:
            waiting = [t for t in tasks if not t.done()]
            if len(waiting) >= args.jobs + 1:
                waiting[0].result()
            origin = args.volume or args.output
            check(shutil.disk_usage(origin).free > args.reserve + args.chunk, "space floor")
            block = tempfile.TemporaryFile(dir=args.output)
            digest, n = hashlib.sha256(), 0
            while n < args.chunk:
                buf = src.read(min(BLOCK, args.chunk - n))
                if not buf:
                    break
                digest.update(buf)
                raw.update(buf)
                n += len(buf)
                block.write(buf)
            if not n:
                block.close()
                break
            size += n
            prefix = f"h9-b33-{q[2].lower()}-{len(tasks)+1:03d}-"
            name = prefix + digest.hexdigest()[:16] + ".xz"
            tasks.append(pool.submit(encode, block, args.output / name, n, digest.hexdigest(), args.preset))
            if n != args.chunk:
                break
    check(raw.hexdigest() == identity["sha256"], "source digest does not match replay")
    return receipt, dict(**identity, raw_size=size), tasks


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("input", type=Path, help="private H9 replay report with local .gz paths")
    p.add_argument("output", type=Path)
    p.add_argument("--jobs", type=int, default=2)
    p.add_argument("--preset", type=int, default=9, choices=range(10))
    p.add_argument("--chunk-mib", type=int, default=640)
    p.add_argument("--volume", type=Path, help="host volume to monitor for free space")
    p.add_argument("--reserve-gib", type=int, default=4)
    a = p.parse_args()
    check(1 <= a.jobs <= 32 and 1 <= a.chunk_mib <= 1024 and a.reserve_gib >= 0, "invalid limits")
    a.reserve, a.chunk = a.reserve_gib << 30, a.chunk_mib << 20
    a.output.mkdir(parents=True, exist_ok=True)
    (a.output / "receipts").mkdir(exist_ok=True)
    rows = json.loads(a.input.read_bytes())["parts"]
    check(1 <= len(rows) <= 118 and len({r["history"].split()[2] for r in rows}) == len(rows),
          "unexpected inventory")
    pending, completed = [], []
    start = time.monotonic()
    # Limit open scratch files across many small representatives too.
    def finish(wait):
        keep = []
        for receipt, item, tasks in pending:
            if wait or all(t.done() for t in tasks):
                item["volumes"] = [t.result() for t in tasks]
                atomic_json(receipt, item)
                completed.append(item)
            else:
                keep.append((receipt, item, tasks))
        pending[:] = keep
    with ThreadPoolExecutor(a.jobs) as pool:
        for row in sorted(rows, key=lambda r: -Path(r["file"]).stat().st_size):
            finish(False)
            if sum(not t.done() for _, _, tasks in pending for t in tasks) >= a.jobs + 1:
                pending[0][2][-1].result()
                finish(False)
            result = pack(row, a, pool)
            if isinstance(result, tuple):
                pending.append(result)
            else:
                completed.append(result)
        finish(True)
    print("PACK COMPLETE", len(completed), "roots", sum(x["raw_size"] for x in completed),
          "raw", sum(v["size"] for x in completed for v in x["volumes"]),
          "xz bytes", round(time.monotonic() - start, 1), "s", flush=True)


if __name__ == "__main__":
    main()
