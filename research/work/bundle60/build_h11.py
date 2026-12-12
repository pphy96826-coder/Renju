"""Build an offline all-board explorer from the H11 source and its adjudication records."""
import base64
import gzip
import json
from collections import Counter
from pathlib import Path

from h11 import current54, demand, digest, group, ranks, validate8

D = Path(__file__).resolve().parent
ALL = (1 << 225) - 1


def load(path):
    return json.loads(path.read_bytes())


def block(path, sha):
    demand(digest(path) == sha, 'damaged block '+path.name)
    return json.loads(gzip.decompress(path.read_bytes()))


def mask(cells):
    n = 0
    for c in cells:
        demand(type(c) is int and 0 <= c < 225 and not n >> c & 1, 'duplicate or off board')
        n |= 1 << c
    return n


def board(path):
    return mask(path[::2]), mask(path[1::2])


def source(index):
    root = current54()
    parts = load(root/'index.json')
    filename = index['source']+'.json.gz'
    demand(filename in [x['file'] for x in parts['parts']], 'unlisted H11 source')
    claim, = block(root/filename, index['source'])
    g = claim['graph']
    demand(group(g['path']) == 'H8 H11' and group([g['nodes'][0]['black']]) == 'H6'
           and validate8(g, ranks(g), bytes.fromhex(parts['profile']), 35).hex()
           == claim['digest'] == index['id'], 'wrong H11 source')
    paths = {}

    def visit(i, q):
        z = g['nodes'][i]
        if 'white' not in z:
            return
        if i in paths:
            demand(board(q) == board(paths[i]), 'invalid transposition')
            return
        paths[i] = q
        for w in z['order']:
            visit(z['white'][str(w)], q+[z['black'], w])

    visit(0, g['path'])
    return g['nodes'], paths


def assemble():
    full = D/'all-h11'/'h11-full'
    judge = D/'all-h11'/'h11-judge'
    a, b = load(full/'index.json'), load(judge/'index.json')
    demand(a['id'] == b['id'] and a['source'] == b['source'] and
           len(a['parts']) == len(b['parts']) and 'no pass' in b['profile']
           and '35 ply' in b['profile'], 'incompatible adjudication')
    nodes, paths = source(b)
    entries, counts = {}, Counter()
    for part, (ha, hb) in enumerate(zip(a['parts'], b['parts'])):
        name = str(part)+'.gz'
        raw, verified = block(full/name, ha), block(judge/name, hb)
        demand(verified['src'] == ha and [x[0] for x in raw] == [x[0] for x in verified['rows']],
               'part lineage')
        for row, candidate in zip(verified['rows'], raw):
            i, blocks, links, gaps, counter = row
            demand(i in paths and i not in entries and counter is None and candidate[4] is None
                   and links == candidate[2], 'node or links')
            z, q = nodes[i], paths[i]
            after = q+[z['black']]
            used = mask(after)
            counts.update(branches=1, white=225-len(after), linked=len(links), missing=len(gaps))
            for w, j in links:
                demand(z['white'].get(str(w)) == j and board(after+[w]) == board(paths[j])
                       and not used >> w & 1, 'link')
                used |= 1 << w
            open_mask = mask(gaps)
            demand(not used & open_mask and not mask(candidate[3]) & ~open_mask, 'open points')
            used |= open_mask
            proposed = {tuple(line):int(bits, 16) for line, bits in candidate[1]}
            for line, bits in blocks:
                m = int(bits, 16)
                demand(0 < m <= ALL and not used & m and not m & ~proposed.get(tuple(line), 0)
                       and line and not mask(line) & (m | mask(after)) and
                       len(after)+2*len(line) <= 35, 'invalid or unverified tactical line')
                used |= m
                counts['accepted'] += m.bit_count()
            demand(used == ALL, 'unclassified reply')
            order = {w:k for k,w in enumerate(z['order'])}
            entries[i] = [z['black'], blocks, sorted(links, key=lambda pair:order[pair[0]]), len(gaps)]
    demand(entries.keys() == paths.keys() and all(b['stats'].get(k, 0) == n for k,n in counts.items())
           and counts['white'] == a['stats']['white'], 'adjudication counts')

    # A node closes only when every direct gap is gone and every linked child closes.
    solved, used = set(), set()
    for i in sorted(entries, key=lambda j:-len(paths[j])):
        black, blocks, links, n = entries[i]
        end = 0
        if not n and all(j in solved for w,j in links):
            solved.add(i)
            used.update(j for w,j in links)
            end = max([len(paths[i])+1+2*len(line) for line,_ in blocks]
                      + [entries[j][4] for _,j in links])
            demand(end <= 35, 'proof horizon')
        entries[i].append(end)
    demand(sorted(solved) == b['solved'] and sorted(solved-used) == sorted(b['roots']),
           'closure disagrees with adjudication')

    reachable = {}

    def follow(i, seq):
        if i in reachable:
            return
        reachable[i] = seq
        for w,j in entries[i][2]:
            follow(j, seq+[w])

    follow(0, [])
    good = solved.intersection(reachable)
    depth = min((len(reachable[i]) for i in good), default=None)
    shortcuts = [reachable[i] for i in reachable if i in good and len(reachable[i]) == depth]
    demand(len(shortcuts) == sum(len(paths[i]) == 2+2*depth for i in solved)
           if depth is not None else not solved, 'unreachable shallow proof')
    counts.update(solved=len(solved), roots=len(solved-used), reachable=len(reachable),
                  reachedSolved=len(good))
    # Select a real long attack; prefer a fully closed starting node on ties.
    _, _, _, j, bits = max((len(line), j in good, -len(seq), j, int(m, 16))
                           for j, seq in reachable.items() for line, m in entries[j][1])
    demo = [reachable[j], (bits & -bits).bit_length()-1]
    return dict(start=paths[0], shortcuts=shortcuts, demo=demo, rows={i:entries[i] for i in reachable},
                counts=counts, proof=b['id'], judge=digest(judge/'index.json'),
                referee=b['referee'], source=b['source'])


if __name__ == '__main__':
    data = assemble()
    raw = json.dumps(data, separators=(',',':')).encode()
    payload = base64.b64encode(gzip.compress(raw, compresslevel=6, mtime=0)).decode()
    template = (D/'h11-full.html.in').read_text()
    demand(template.count('__PAYLOAD__') == 1, 'template')
    (D/'H11-v57.html').write_text(template.replace('__PAYLOAD__', payload))
    print('H11', data['counts'], 'shallow', len(data['shortcuts']), 'bytes', len(payload))
