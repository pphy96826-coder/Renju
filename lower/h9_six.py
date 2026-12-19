"""Create a small construction aid from the checker's actual top-level edges.
Offsets use the full decompressed H35c file (including the header), with the
end exclusive. The index cannot stand in for a certificate.
SPDX-License-Identifier: GPL-3.0-only
"""
import csv
import io
import subprocess
from tempfile import TemporaryFile

from defense import cell, need, parsed

FIELDS = ("black3", "white4", "black5", "white6", "nodes", "begin", "end")


def export_fifths(exe, row, chunks, expected):
    """Run the same validator with its built-in path collection enabled."""
    with TemporaryFile() as output, TemporaryFile() as errors:
        with subprocess.Popen([str(exe), "--export", "14", "221"], stdin=subprocess.PIPE,
                              stdout=output, stderr=errors) as p:
            try:
                for buf in chunks:
                    p.stdin.write(buf)
                p.stdin.close()
            except BaseException:
                p.kill()
                raise
            status = p.wait()
        errors.seek(0)
        need(status == 0, "replay failed " + errors.read(512).decode(errors="replace"))
        output.seek(0)
        response = output.readline().split()
        need(len(response) >= 6 and response[0] == b"PASS" and response[6:] == expected.split(),
             "unexpected checker header")
        counts = list(map(int, response[1:6]))
        records = []
        q = parsed(row["history"])
        offset = len(expected) + 1
        for line in output:
            fields = line.split()
            if fields[0] == b"HEAVY":
                continue
            need(fields[:2] == [b"SAMPLE", b"221"] and len(fields) == 11, "unexpected export")
            nodes, start, stop, *moves = map(int, fields[2:])
            need(tuple(moves[:4]) == q and len(set(moves)) == 6 and all(0 <= p < 225 for p in moves),
                 "unexpected path")
            records.append(tuple(map(cell, moves[2:])) + (nodes, offset + start, offset + stop))
    records.sort(key=lambda r: r[5])
    need([r[2] for r in records] == [cell(p) for p in range(225) if p not in q],
         "this index requires the explicit fifth moves of the v1 release")
    pos = offset + 1
    for _, _, _, _, n, start, stop in records:
        need(n > 0 and start == pos + 1 and start < stop, "incorrect subtree bounds")
        pos = stop
    need(pos == row["raw_size"] and 1 + sum(r[4] for r in records) == counts[0],
         "index does not cover the parent")
    return counts, records


def as_csv(rows):
    text = io.StringIO()
    table = csv.writer(text, lineterminator="\n")
    table.writerow(FIELDS)
    table.writerows(rows)
    return text.getvalue().encode()
