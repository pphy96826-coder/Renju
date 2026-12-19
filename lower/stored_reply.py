"""Recheck previously stored whole replies before scheduling equivalent split work.
SPDX-License-Identifier: GPL-3.0-only
"""
import gzip
import json
import re
import time
from collections import Counter
from pathlib import Path
from defense import digest, header, need, parsed
from share_moves import key, transfer


class ProvenReplies:
    """The index only locates bytes. Every reused decision is replayed on its target."""
    def __init__(self, folders, end):
        self.end = end
        self.entries = {}
        self.sources = []
        self.stats = Counter()
        for folder in folders:
            folder = Path(folder)
            log = folder / 'trials.jsonl'
            data = log.read_bytes()
            self.sources.append(digest(data))
            for line in data.splitlines():
                rec = json.loads(line)
                if rec.get('result') != 'SAFE' or rec.get('through') != end:
                    continue
                if rec.get('verified_nodes', 0) <= 0:
                    continue
                q = parsed(rec['head'])
                if len(q) % 2 == 0 or end - len(q) < 2:
                    continue
                need(len(q) == len(set(q)) and q[0] == 112, 'malformed saved head')
                reply = parsed(rec['reply'])
                need(len(reply) == 1 and reply[0] not in q, 'invalid saved move')
                sha = rec['sha256']
                need(re.fullmatch('[0-9a-f]{64}', sha), 'invalid proof filename')
                f = folder / 'proofs' / (sha + '.bin.gz')
                if not f.is_file():
                    self.stats['missing'] += 1
                    continue
                # For short tails only allow the exact move order. A rotation tag
                # is not accepted by the replay grammar close to the leaves.
                self.entries.setdefault(self.index(q), {}).setdefault(q, (f, sha, q + reply))

    def index(self, q):
        return (0, q) if self.end - len(q) < 8 else (1, key(q, self.end))

    def get(self, q, replay):
        options = self.entries.get(self.index(q))
        if not options:
            return None
        start = time.monotonic()
        f, sha, h = options.get(q) or next(iter(options.values()))
        data = gzip.decompress(f.read_bytes())
        need(digest(data) == sha, 'stored proof SHA-256 mismatch')
        tag, end, actual, _ = header(data)
        need(tag == b'H35c' and end == self.end and actual == h, 'stored proof header mismatch')
        doc = transfer(data, q, end)
        # This includes a check of the new prefix, not just the original.
        count = replay.check(doc, q, end)
        need(count['verified_nodes'] > 0, 'empty stored reply')
        self.stats['hits'] += 1
        self.stats['transformed'] += h[:-1] != q
        self.stats['bytes'] += len(doc)
        self.stats['verified_nodes'] += count['verified_nodes']
        self.stats['seconds'] += time.monotonic() - start
        return doc
