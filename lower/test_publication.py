"""Negative controls for the distribution layer. Run in lower/ after build_all.sh.
SPDX-License-Identifier: GPL-3.0-only
"""
import copy
import csv
import io
import json
import lzma
from pathlib import Path
import ssl
import tempfile
import unittest
from unittest.mock import patch

from construct import heads, openings, index_rows, Reader
from cover import combine
from defense import Worker, Replay, parsed, digest, encode, raw
from tools.make_manifest import assemble, public_files
from verify import expand, frames, layout, check_one, MANIFEST, download_context


def fixture():
    """Index-shaped metadata for coverage tests only. No proof is asserted."""
    rows, receipts = [], []
    for q in openings():
        name = encode(q)
        id_ = digest(name.encode())
        part = dict(history=name, end=33, sha256=id_, verified_nodes=1)
        row = dict(part, file="local-path-not-for-publication")
        rows.append(row)
        v = dict(name=f"h9-b33-{name.split()[2].lower()}-001-{id_[:16]}.xz", raw_size=80,
                 raw_sha256=id_, sha256=id_, size=40)
        receipts.append(dict(part, raw_size=80, volumes=[v]))
    r = dict(parts=rows, after="H8 H9", through=33, answers=combine(rows, "H9", 33),
             verified_nodes=len(rows))
    return r, receipts


class Publication(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source, cls.receipts = fixture()
        cls.metadata = assemble(cls.source, cls.receipts)

    def test_root_choices_and_queue(self):
        roots = openings()
        self.assertEqual(len(roots) * 221, 26078)
        self.assertEqual(len(heads(roots)), 21414)
        self.assertEqual(len(layout(self.metadata)), 223)
        self.assertEqual(self.metadata["answers"]["I9"], "G7")
        self.assertEqual(self.metadata["answers"]["G9"], "I7")

    def test_mac_download_uses_system_roots_only_for_empty_defaults(self):
        missing = ssl.get_default_verify_paths()._replace(cafile=None, capath=None)
        with patch("verify.sys.platform", "darwin"), patch.dict("os.environ", {}, clear=True), \
                patch("verify.ssl.get_default_verify_paths", return_value=missing) as paths, \
                patch("verify.Path.is_file", return_value=True), \
                patch("verify.ssl.create_default_context") as context:
            self.assertIs(download_context(), context.return_value)
            context.assert_called_once_with(cafile="/etc/ssl/cert.pem")
            for setting in (missing.openssl_cafile_env, missing.openssl_capath_env):
                with patch.dict("os.environ", {setting: "/custom"}):
                    self.assertIsNone(download_context())
            paths.return_value = missing._replace(cafile="/already-configured")
            self.assertIsNone(download_context())
            self.assertEqual(context.call_count, 1)

    def test_manifest_rejects_wrong_history_or_digest(self):
        for key, fake in (("history", "H8 H9 A1 H8"), ("end", 31), ("sha256", "0" * 64),
                          ("verified_nodes", 2)):
            receipts = copy.deepcopy(self.receipts)
            receipts[0][key] = fake
            with self.assertRaises((ValueError, KeyError)):
                assemble(self.source, receipts)
        with self.assertRaises(ValueError):
            assemble(self.source, self.receipts[1:])

    def test_wrong_reflection_and_duplicate_rejected(self):
        m = copy.deepcopy(self.metadata)
        m["answers"]["G9"] = "G7"
        with self.assertRaises(ValueError):
            layout(m)
        m = copy.deepcopy(self.metadata)
        m["parts"][0] = m["parts"][1]
        with self.assertRaises(ValueError):
            layout(m)
        m = copy.deepcopy(self.metadata)
        m["parts"][0]["volumes"][0]["name"] = "../escape.xz"
        with self.assertRaises(ValueError):
            layout(m)

    def test_index_sanitized_and_reproducible(self):
        result = public_files(self.metadata)
        self.assertNotIn(b"local-path", b"".join(result.values()))
        table = list(csv.DictReader(io.StringIO(result["black-thirds.csv"].decode())))
        self.assertEqual((len(table), sum(int(r["reflected"]) for r in table)), (223, 105))
        if MANIFEST.is_file():
            for name, data in public_files(json.loads(MANIFEST.read_bytes())).items():
                self.assertEqual((MANIFEST.parent / name).read_bytes(), data, name)

    def test_published_report_and_sixth_move_offsets(self):
        # This checks the tables against each other. Full replay checks the moves.
        if not MANIFEST.is_file():
            self.skipTest("custom construction without the release manifest")
        blob = MANIFEST.read_bytes()
        m = json.loads(blob)
        layout(m)
        report = json.loads((MANIFEST.parent / "replay.json").read_bytes())
        self.assertIs(report["full"], True)
        self.assertEqual(report["manifest_sha256"], digest(blob))
        for key in ("after", "through", "answers"):
            self.assertEqual(report[key], m[key])
        self.assertEqual(report["verified_nodes"], m["nodes"])
        self.assertEqual(len(report["parts"]), 118)
        index = index_rows(openings())
        for row, replayed in zip(m["parts"], report["parts"]):
            for key in ("history", "end", "sha256", "verified_nodes"):
                self.assertEqual(row[key], replayed[key])
            q = parsed(row["history"])
            pos, total = len(raw(33, q, b"")) + 1, 1
            for b in range(225):
                if b not in q:
                    _, n, start, stop = index[q + (b,)]
                    self.assertEqual(start, pos + 1)
                    self.assertTrue(stop > start and n > 0)
                    pos, total = stop, total + n
            self.assertEqual((pos, total), (row["raw_size"], row["verified_nodes"]))

    def test_xz_exact_end(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "member.xz"
            plain = b"example" * 300000
            blob = lzma.compress(plain, preset=1)
            meta = dict(sha256=digest(blob), raw_sha256=digest(plain), size=len(blob),
                        raw_size=len(plain))
            p.write_bytes(blob)
            self.assertEqual(b"".join(expand(meta, p)), plain)
            for bad in (blob[:-1], blob + b"!", blob + blob):
                p.write_bytes(bad)
                with self.assertRaises((ValueError, lzma.LZMAError)):
                    list(expand(dict(meta, size=len(bad), sha256=digest(bad)), p))
            p.write_bytes(blob)
            for key, value in (("sha256", "f" * 64), ("raw_sha256", "a" * 64),
                               ("raw_size", len(plain) - 1)):
                with self.assertRaises(ValueError):
                    list(expand(dict(meta, **{key: value}), p))

    def test_split_inside_header(self):
        data = raw(33, parsed("H8 H9 O15 G9"), b"payload")
        with tempfile.TemporaryDirectory() as folder:
            cache = Path(folder)
            row = dict(history="H8 H9 O15 G9", sha256=digest(data), volumes=[])
            for i, block in enumerate([data[:5], data[5:17], data[17:]]):
                content = lzma.compress(block, preset=0)
                name = str(i) + ".xz"
                (cache / name).write_bytes(content)
                row["volumes"].append(dict(name=name, size=len(content), sha256=digest(content),
                                           raw_size=len(block), raw_sha256=digest(block)))
            self.assertEqual(b"".join(frames(row, cache, False)), data)
            for k, v in [("history", "H8 H9 O15 I9"), ("sha256", "f"*64),
                         ("volumes", row["volumes"][::-1])]:
                with self.assertRaises(ValueError):
                    list(frames(dict(row, **{k:v}), cache, False))

    def test_replayed_corruption_even_with_new_digest(self):
        q = parsed("H8 H9 O15 G9 A1")
        with Worker(33, 500000, 40, "build/mirror") as worker:
            r, payload = worker.search(q)
        self.assertIsNotNone(payload)
        with Replay(cross=True) as checker:
            count = checker.check(payload, q, 33)["verified_nodes"]
        with tempfile.TemporaryDirectory() as folder:
            base = Path(folder)
            for bad in (payload[:-1], payload + b"\xff",
                        payload.split(b"\n")[0] + b"\n\xff\xfe"):
                z = lzma.compress(bad, preset=0)
                (base/"bad.xz").write_bytes(z)
                v = dict(name="bad.xz", size=len(z), sha256=digest(z), raw_size=len(bad),
                         raw_sha256=digest(bad))
                row = dict(volumes=[v], history=encode(q)+" "+r["reply"], end=33,
                           raw_size=len(bad), sha256=digest(bad), verified_nodes=count)
                with self.assertRaises((ValueError, BrokenPipeError)):
                    check_one(row, base, False, Path("build/replay"))

    def test_forward_cursor(self):
        source = Reader([b"ab", b"cd", b"ef"])
        source.exact(b"a")
        self.assertEqual(b"".join(source.take(3)), b"bcd")
        with self.assertRaises(ValueError):
            source.finish()
        with self.assertRaises(ValueError):
            list(Reader([b"x"]).take(2))


if __name__ == "__main__":
    unittest.main()
