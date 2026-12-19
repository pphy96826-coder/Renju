#!/usr/bin/env python3
"""Replay the whole H8 H9 lower-bound certificate or one named Black third.
Uses only the Python standard library, the standalone C++ checker and proof files.
SPDX-License-Identifier: GPL-3.0-only
"""
import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import hashlib
import http.client
import json
import lzma
import os
from pathlib import Path
import re
import shlex
import ssl
import subprocess
import sys
from tempfile import NamedTemporaryFile, TemporaryDirectory
import time
import urllib.error
import urllib.request

from check import cell, need
from cover import combine
from defense import Replay, atomic, encode, parsed, raw

BASE = Path(__file__).resolve().parent
MANIFEST = BASE / "data" / "manifest.json"
RELEASE = "h9-b33-v1"
URL = "https://github.com/pphy96826-coder/Renju/releases/download/" + RELEASE + "/"
BLOCK = 1 << 20
PROOF_ID = "renju-h8-h9-33-v1"


def exact_digest(value):
    return isinstance(value, str) and re.fullmatch("[a-f0-9]{64}", value)


def reflect(p):
    return p // 15 * 15 + 14 - p % 15


def ownership(parts):
    result = {}
    for r in parts:
        p = parsed(r["history"])[2]
        for b in {p, reflect(p)}:
            need(cell(b) not in result, "duplicate orbit")
            result[cell(b)] = r
    return result


def layout(m):
    """Coverage, reflection and file accounting. This does not prove survival."""
    need(m["format"] == PROOF_ID and m["after"] == "H8 H9" and
         m["through"] == 33 and m["release"] == RELEASE, "wrong proof or version")
    parts = m["parts"]
    need(len(parts) == 118, "requires 118 representatives")
    names = set()
    for r in parts:
        h = parsed(r["history"])
        need(len(h) == len(set(h)) == 4 and h[:2] == (112, 97) and
             encode(h) == r["history"] and r["end"] == 33, "incorrect history")
        need(type(r["verified_nodes"]) is int and r["verified_nodes"] > 0 and
             exact_digest(r["sha256"]), "missing replay record")
        need(1 <= len(r["volumes"]) <= 999, "invalid part count")
        total = 0
        for i, v in enumerate(r["volumes"], 1):
            need(exact_digest(v["sha256"]) and exact_digest(v["raw_sha256"]), "invalid volume hash")
            name = f"h9-b33-{cell(h[2]).lower()}-{i:03d}-{v['raw_sha256'][:16]}.xz"
            need(name == v["name"] and name not in names, "wrong order, name or duplicate")
            names.add(name)
            need(type(v["size"]) is int and 0 < v["size"] < 2**31 and
                 type(v["raw_size"]) is int and 0 < v["raw_size"] <= 2**30, "volume size")
            total += v["raw_size"]
        need(total == r["raw_size"], "history byte count")
    replies = combine(parts, "H9", 33)
    need(len(replies) == 223 and m["answers"] == replies, "incorrect reflected answers")
    need(m["volumes"] == len(names) and len(names) <= 1000 and
         m["bytes"] == sum(v["size"] for r in parts for v in r["volumes"]) and
         m["raw_bytes"] == sum(r["raw_size"] for r in parts) and
         m["nodes"] == sum(r["verified_nodes"] for r in parts), "aggregate mismatch")
    return ownership(parts)


def sha_file(path):
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(BLOCK), b""):
            h.update(block)
    return h.hexdigest()


def download_context():
    """Use the system CA bundle if a macOS Python has no default trust paths."""
    if sys.platform == "darwin":
        trust = ssl.get_default_verify_paths()
        system = Path("/etc/ssl/cert.pem")
        if (not trust.cafile and not trust.capath and
                trust.openssl_cafile_env not in os.environ and
                trust.openssl_capath_env not in os.environ and system.is_file()):
            return ssl.create_default_context(cafile=str(system))
    return None


def acquire(v, cache, download):
    target = cache / v["name"]
    if target.exists():
        need(target.is_file() and target.stat().st_size == v["size"], f"bad size {target}")
        return target
    if not download:
        raise FileNotFoundError(f"missing {target}. Use --download to fetch it.")
    cache.mkdir(parents=True, exist_ok=True)
    for attempt in range(4):
        tmp = None
        try:
            request = urllib.request.Request(URL + v["name"], headers={"User-Agent": "Renju-H9-verifier/1"})
            with urllib.request.urlopen(request, timeout=120, context=download_context()) as source:
                need(source.geturl().startswith("https://"), "unexpected redirect")
                total, digest = 0, hashlib.sha256()
                with NamedTemporaryFile(dir=cache, delete=False) as dest:
                    tmp = Path(dest.name)
                    for block in iter(lambda: source.read(BLOCK), b""):
                        total += len(block)
                        need(total <= v["size"], "excess download")
                        digest.update(block)
                        dest.write(block)
            if total != v["size"]:
                raise OSError("truncated response")
            need(digest.hexdigest() == v["sha256"], "unexpected download hash")
            tmp.replace(target)
            return target
        except (OSError, http.client.IncompleteRead, urllib.error.URLError):
            if attempt == 3:
                raise
            time.sleep(2**attempt)
        finally:
            if tmp is not None:
                tmp.unlink(missing_ok=True)


def expand(v, path):
    """Bound output and reject appended bytes, concatenated streams and damaged XZ."""
    outer, inner = hashlib.sha256(), hashlib.sha256()
    compressed = raw_bytes = 0
    dec = lzma.LZMADecompressor(format=lzma.FORMAT_XZ, memlimit=160 << 20)
    with path.open("rb") as src:
        while not dec.eof:
            chunk = src.read(BLOCK) if dec.needs_input else b""
            need(chunk or not dec.needs_input, "truncated XZ")
            compressed += len(chunk)
            need(compressed <= v["size"], "oversized XZ")
            outer.update(chunk)
            buf = dec.decompress(chunk, max_length=BLOCK)
            raw_bytes += len(buf)
            need(raw_bytes <= v["raw_size"], "oversized raw data")
            if buf:
                inner.update(buf)
                yield buf
        need(not dec.unused_data and not src.read(1), "trailing XZ bytes")
    need(compressed == v["size"] and outer.hexdigest() == v["sha256"],
         f"compressed checksum mismatch {path}")
    need(raw_bytes == v["raw_size"] and inner.hexdigest() == v["raw_sha256"],
         f"raw checksum mismatch {path}")


def frames(row, cache, download):
    raw_sha = hashlib.sha256()
    expected = raw(33, parsed(row["history"]), b"")
    header = bytearray()
    for v in row["volumes"]:
        path = acquire(v, cache, download)
        for data in expand(v, path):
            if len(header) < len(expected):
                header.extend(data[:len(expected) - len(header)])
                need(expected.startswith(header), "unexpected prefix, format or horizon")
            raw_sha.update(data)
            yield data
    need(header == expected and raw_sha.hexdigest() == row["sha256"], "assembled proof hash mismatch")


def check_one(row, cache, download, exe, index_six=False):
    then = time.monotonic()
    expected = raw(33, parsed(row["history"]), b"").rstrip()
    if index_six:
        from h9_six import export_fifths
        counts, index = export_fifths(exe, row, frames(row, cache, download), expected)
    else:
        with Replay(exe) as validator:
            counts = validator.frames(row["raw_size"], frames(row, cache, download), expected)
    need(counts[0] == row["verified_nodes"] > 0, "unexpected replay count")
    print("REPLAYED", row["history"], counts[0], f"{time.monotonic()-then:.1f}s", flush=True)
    record = {"history": row["history"], "end": 33, "sha256": row["sha256"],
            "verified_nodes": counts[0], "explicit": counts[1], "grouped": counts[2],
            "white_threat_shortcuts": counts[3], "fouls": counts[4]}
    if index_six:
        record["six"] = index
    return record


def build(directory):
    path = Path(directory) / "replay"
    command = shlex.split(os.environ.get("CXX", "c++"))
    env = os.environ.copy()
    sdk = Path("/Library/Developer/CommandLineTools/SDKs/MacOSX15.sdk")
    if sys.platform == "darwin" and sdk.is_dir():
        # The older CLT linker cannot parse newer arm64e.x1 SDK stubs.
        env.setdefault("SDKROOT", str(sdk))
    subprocess.run(command + ["-std=c++17", "-O3", str(BASE / "src/replay.cpp"), "-o", str(path)],
                   check=True, env=env)
    return path

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--cache", type=Path, default=BASE / "build" / "volumes")
    p.add_argument("--manifest", type=Path, default=MANIFEST,
                   help="use a local index produced by tools/make_manifest.py (offline only)")
    p.add_argument("--download", action="store_true", help="retrieve missing volumes from the pinned release")
    p.add_argument("--jobs", type=int, default=3, help="parallel checker processes")
    p.add_argument("--checker", type=Path, help="use this local executable instead of building from source")
    p.add_argument("--report", type=Path, help="write a report only after every requested replay has passed")
    p.add_argument("--index-six", type=Path, help="also collect actual fifths and White replies during replay")
    mode = p.add_mutually_exclusive_group()
    mode.add_argument("--only", type=str.upper, metavar="B3", help="replay just the orbit of this Black third")
    mode.add_argument("--quick", action="store_true", help="replay the smallest representative only")
    mode.add_argument("--list", action="store_true", help="list all 223 replies without performing replay")
    a = p.parse_args()
    need(1 <= a.jobs <= 64, "invalid number of workers")
    need(not a.download or a.manifest.resolve() == MANIFEST.resolve(),
         "use a local --cache without --download for a custom manifest")
    need(not (a.list and (a.report or a.index_six)), "listing cannot produce a replay report")
    need(not a.index_six or not a.report or a.report.resolve() != a.index_six.resolve(), "duplicate output")
    for out in (a.report, a.index_six):
        need(not out or not out.exists(), "use a fresh output path")
    blob = a.manifest.read_bytes()
    manifest = json.loads(blob)
    owners = layout(manifest)
    if a.list:
        for b in sorted(owners, key=lambda x: parsed(x)[0]):
            print(b, manifest["answers"][b], "using", owners[b]["history"])
        print("INVENTORY ONLY. No replay performed.")
        return
    full = a.only is None and not a.quick
    if a.only is not None:
        need(a.only in owners, "not a legal Black third")
        chosen = [owners[a.only]]
        print("Selected", a.only, "White fourth", manifest["answers"][a.only])
    elif a.quick:
        chosen = [min(manifest["parts"], key=lambda r: r["raw_size"])]
    else:
        chosen = sorted(manifest["parts"], key=lambda r: -r["raw_size"])
    with TemporaryDirectory() as directory:
        exe = a.checker.resolve() if a.checker else build(directory)
        checker_sha = sha_file(exe)
        records = []
        with ThreadPoolExecutor(min(a.jobs, len(chosen))) as pool:
            pending = [pool.submit(check_one, row, a.cache, a.download, exe, bool(a.index_six)) for row in chosen]
            try:
                for task in as_completed(pending):
                    records.append(task.result())
            finally:
                for task in pending:
                    task.cancel()
        need(sha_file(exe) == checker_sha, "executable changed during verification")
    records.sort(key=lambda r: parsed(r["history"])[2])
    total = sum(r["verified_nodes"] for r in records)
    report = dict(full=full, parts=records, verified_nodes=total, through=33, after="H8 H9",
                  manifest_sha256=hashlib.sha256(blob).hexdigest(), checker_sha256=checker_sha)
    if full:
        replies = combine(records, "H9", 33)
        need(replies == manifest["answers"] and len(records) == 118 and
             len(replies) == 223 and total == manifest["nodes"], "incomplete strategy")
        report["answers"] = replies
        print("PASS H8 H9 through Black 33 | 118/118 representatives | 223/223 Black thirds |", total, "nodes")
    else:
        print("PARTIAL PASS. Only one representative was checked. No full lower bound.")
    if a.index_six:
        from h9_six import as_csv
        index = [line for r in records for line in r.pop("six")]
        need(len(index) == 221 * len(records), "incomplete index")
        atomic(a.index_six, as_csv(index))
    if a.report:
        need(not a.report.exists(), "refusing to overwrite an existing report")
        atomic(a.report, (json.dumps(report, indent=2, sort_keys=True) + "\n").encode())


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, lzma.LZMAError, KeyError, subprocess.CalledProcessError) as exc:
        sys.exit(f"FAILED: {exc}")
