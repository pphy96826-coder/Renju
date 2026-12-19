#!/usr/bin/env python3
"""Bind the 118 checked H35c histories to the exact public XZ streams.
Do not copy working paths, machine names or ambient search state into the release.
SPDX-License-Identifier: GPL-3.0-only
"""
import argparse
import csv
import io
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from verify import PROOF_ID, RELEASE, layout, sha_file
from defense import parsed, need, atomic

BRANCH = ("history", "end", "sha256", "verified_nodes")
VOLUME = ("name", "size", "sha256", "raw_size", "raw_sha256")


def assemble(replayed, receipts):
    need(replayed["after"] == "H8 H9" and replayed["through"] == 33, "unexpected experiment")
    need(len(replayed["parts"]) == len(receipts) == 118, "requires all 118 parents")
    checked = {r["history"]: {k: r[k] for k in BRANCH} for r in replayed["parts"]}
    need(len(checked) == 118, "duplicate replay record")
    parts = []
    for row in sorted(receipts, key=lambda x: parsed(x["history"])[2]):
        record = {k: row[k] for k in BRANCH}
        need(record == checked.pop(record["history"]), "compressed source does not match replay")
        items = [{k: v[k] for k in VOLUME} for v in row["volumes"]]
        parts.append(dict(**record, raw_size=row["raw_size"], volumes=items))
    volumes = [v for r in parts for v in r["volumes"]]
    result = dict(format=PROOF_ID, release=RELEASE, after="H8 H9", through=33,
                  answers=replayed["answers"], parts=parts, nodes=replayed["verified_nodes"],
                  raw_bytes=sum(r["raw_size"] for r in parts), volumes=len(volumes),
                  bytes=sum(v["size"] for v in volumes))
    layout(result)
    return result


def public_files(m):
    owners = layout(m)
    text = io.StringIO()
    table = csv.writer(text, lineterminator="\n")
    table.writerow(("black3", "white4", "stored_black3", "stored_white4", "reflected",
                    "stored_nodes", "stored_xz_bytes", "stored_volumes"))
    for b in sorted(owners, key=parsed):
        row = owners[b]
        _, _, source, w = row["history"].split()
        table.writerow((b, m["answers"][b], source, w, int(source != b), row["verified_nodes"],
                        sum(v["size"] for v in row["volumes"]), len(row["volumes"])))
    checksums = sorted((v["name"], v["sha256"]) for r in m["parts"] for v in r["volumes"])
    return {
        "manifest.json": (json.dumps(m, indent=2, sort_keys=True) + "\n").encode(),
        "black-thirds.csv": text.getvalue().encode(),
        "SHA256SUMS": "".join(f"{sha}  {name}\n" for name, sha in checksums).encode()
    }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("replay", type=Path, help="complete 118-parent replay report")
    p.add_argument("cache", type=Path, help="volume directory containing receipts/")
    p.add_argument("out", type=Path, help="destination for the three index files")
    a = p.parse_args()
    rows = [json.loads(f.read_bytes()) for f in (a.cache / "receipts").glob("*.json")]
    m = assemble(json.loads(a.replay.read_bytes()), rows)
    volumes = [v for r in m["parts"] for v in r["volumes"]]
    need({f.name for f in a.cache.glob("*.xz")} == {v["name"] for v in volumes},
         "unexpected or missing XZ volumes")
    for v in volumes:
        path = a.cache / v["name"]
        need(path.stat().st_size == v["size"] and sha_file(path) == v["sha256"],
             "damaged file " + v["name"])
    files = public_files(m)
    for name, data in files.items():
        path = a.out / name
        need(not path.exists() or path.read_bytes() == data, "use a fresh output directory")
    for name, data in files.items():
        atomic(a.out / name, data)
    print("INDEX ONLY. Run verify.py on these volumes for the lower bound.")
    print("118 representatives", m["volumes"], "files", m["bytes"], "bytes", m["nodes"], "nodes")


if __name__ == "__main__":
    main()
