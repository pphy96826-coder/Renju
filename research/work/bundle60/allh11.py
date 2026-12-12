#!/usr/bin/env python3
"""Offline integrity and AND-closure replay of the archived H8 H11 all-empty experiment.

Reads the pinned source and *judged* records. This does not invoke the external
rules verifier, rerun tactical search, or treat candidate masks as certificates.
Run python3 -B allh11.py [--json] in the bundle.
"""
from collections import Counter, defaultdict
from pathlib import Path
import argparse
import gzip
import hashlib
import json
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE if (HERE/'width8').is_dir() else HERE.parent/'bundle57'
sys.path.insert(0, str(ROOT))
from verify8 import B, group, ranks, validate8

SOURCE = '647f661bcb2edf30e0f27b0b0a16cc0495610b197fa10fb6066670968b3fc99a'
CLAIM = '9e1431e8fae2522ea7e70c020d5402135aae6c44b0e42337954fc4d617f60bf4'
PROFILE = '7c560c3fa315acc30e0acdc222796355a3c9ccfe13df10d880b9bcae8f208bfb'
INDEX = {
    'h11-full': '354eb41cc7779f65dcd10e937500b0a2449bccf6fc9ecffb78983bcd3165eda2',
    'h11-judge': 'dc55c9728b335bc72876acf8ac006bc3b79d4f2c47ca7708dd202c8317923091',
}
SCOPE = 'H11 following H8; every empty White point, no pass; Black square3_line4; 35 ply'
FULL = (1 << 225) - 1
PARTS = 180


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def js(obj):
    return json.dumps(obj, separators=(',', ':'), sort_keys=True, ensure_ascii=False).encode()


def record(path, stamp=None, compressed=False):
    data = path.read_bytes()
    if stamp is not None:
        require(sha(data) == stamp, 'digest mismatch '+str(path))
    return json.loads(gzip.decompress(data) if compressed else data)


def cell(x):
    return type(x) is int and 0 <= x < 225


def mask(points):
    value = 0
    for w in points:
        require(cell(w) and not value & (1 << w), 'duplicate or invalid point')
        value |= 1 << w
    return value


def board(p):
    return (mask(p[::2]) << 225) | mask(p[1::2])


def near(a, b):
    x, y = abs(a % 15 - b % 15), abs(a // 15 - b // 15)
    return max(x, y) <= 3 or (max(x, y) == 4 and (not x or not y or x == y))


AREA = [mask(w for w in range(225) if near(b, w)) for b in range(225)]


def area(p):
    out = 0
    for w in p:
        out |= AREA[w]
    return out


def white_five(q):
    x, y = q[-1] % 15, q[-1] // 15
    stones = {(w % 15, w // 15) for w in q[1::2]}
    for dx, dy in [(1, 0), (0, 1), (1, 1), (1, -1)]:
        n = 1
        for sign in (-1, 1):
            i = sign
            while (x + i*dx, y + i*dy) in stones:
                n += 1
                i += sign
        if n >= 5:
            return True
    return False


def source():
    width = ROOT/'width8'
    scope = record(width/'scope.json')
    require(scope['id'] == sha(js(scope['spec'])) == PROFILE, 'source profile')
    release = ROOT/'v54'/'integrated'
    previous = record(ROOT/'v54/current.json')
    require(previous['release'] == 'integrated', 'v54 release')
    record(release/'delta.json', previous['sha256'])
    ix = record(release/'index.json')
    require(ix['profile'] == PROFILE and [z['file'] for z in ix['parts']] ==
            [SOURCE+'.json.gz'], 'unbound H11 receipt')
    doc, = record(release/(SOURCE+'.json.gz'), SOURCE, True)
    g = doc['graph']
    nodes = g['nodes']
    require(g['path'] == [112, 67] and nodes[0]['black'] == 142 and
            len(nodes) == doc['nodes'] == ix['nodes'] == 43279, 'H11 opening')
    orders = ranks(g)
    require(validate8(g, orders, bytes.fromhex(PROFILE), 35).hex() == doc['digest'] == CLAIM,
            'width-8 claim mismatch')
    # H11 is one of the four extra width-8 openings. Its frozen orders come
    # from top/openings and the v54 supplementary file, never the candidate masks.
    frozen = {}
    def bind(q, ws):
        if q[:2] != b'\x70\x43':
            return
        k = B.raw(q).hex()
        require(frozen.setdefault(k, ws) == ws, 'H11 rank drift')
    for row in record(width/'top.json')['roots'] + [
            x['candidates'][0] for x in record(width/'openings.json')['targets']]:
        bind(bytes.fromhex(row['p']) + bytes([row['b']]), row['ord'])
    for h, ws, _ in record(release/'extra.json'):
        if h.startswith('7043'):
            bind(bytes.fromhex(h), ws)
    require(orders and all(frozen.get(k) == order for k, order in orders.items()),
            'unfrozen H11 policy')
    for version in [55, 56, 57]:
        d = ROOT/('v'+str(version))
        snap = record(d/'current.json')
        meta = record(d/snap['release']/'delta.json', snap['sha256'])
        require(meta['profile'] == PROFILE and meta['previous'] == previous['sha256'] and
                meta['reused'].count(CLAIM) == 1, 'inactive H11 receipt')
        previous = snap
    paths, starts = {}, {}
    def visit(p, j):
        if j in paths:
            require(board(paths[j]) == board(p), 'nonidentical transposition')
            return
        paths[j] = p
        n = nodes[j]
        if 'white' not in n:
            return
        starts[j] = p
        require(len(p) <= 32 and not white_five(p) and n['black'] not in p and
                area(p) & (1 << n['black']), 'illegal structural prefix')
        a = p + bytes([n['black']])
        for w in n['order']:
            require(area(a) & (1 << w), 'out-of-zone frozen reply')
            visit(a + bytes([w]), n['white'][str(w)])
    visit(bytes(g['path']), 0)
    require(len(paths) == len(nodes) and len(starts) == 6727 and
            len({board(p) for p in paths.values()}) == len(paths), 'source node inventory')
    return nodes, starts, scope['spec']


def load_index(folder, name):
    index = record(folder/name/'index.json', INDEX[name])
    require(index['id'] == CLAIM and index['source'] == SOURCE, 'wrong H11 source')
    require(len(index['parts']) == PARTS and set((folder/name).glob('*.gz')) ==
            {folder/name/(str(i)+'.gz') for i in range(PARTS)}, 'part inventory')
    return index


def partition(row, nodes, starts, accepted):
    """Recreate the white partition independently, without trusting row totals."""
    j, blocks, links, gaps, counter = row
    n, p = nodes[j], starts[j]
    a = p + bytes([n['black']])
    occupied = mask(a)
    full = FULL ^ occupied
    gap = mask(gaps)
    require(gaps == sorted(gaps) and not gap & occupied, 'gap domain')
    if counter is not None:
        require(cell(counter) and counter not in a and white_five(a+bytes([counter])) and
                not links and not blocks and gap == (full if accepted else 0), 'counter')
        return {}, 0, 0, gap
    used = gap
    linked = 0
    for w, k in links:
        require(cell(w) and type(k) is int and k in starts and n['white'].get(str(w)) == k and
                not (used | occupied) & (1 << w) and
                board(a + bytes([w])) == board(starts[k]), 'wrong White link')
        linked |= 1 << w
        used |= 1 << w
    lines = {}
    hits = 0
    for line, h in blocks:
        m = int(h, 16)
        require(type(h) is str and hex(m) == h and 0 < m <= FULL and
                not m & (used | occupied), 'invalid or overlapping VCF mask')
        require(type(line) is list and line and tuple(line) not in lines and
                not mask(line) & (occupied | m), 'invalid attack sequence')
        # White has moved after a. A sequence of n attacks needs 2*n-1
        # additional plies at minimum. The external verifier enforces the
        # actual finish (the last attack can still require two more plies).
        require(len(a) + 2*len(line) <= 35, 'VCF cannot finish in time')
        if accepted:
            stones = occupied
            for b in line:
                require(AREA[b] & stones or not m & ~AREA[b], 'out-of-zone attack')
                stones |= 1 << b
        lines[tuple(line)] = m
        hits |= m
        used |= m
    require(used == full and not (gap | linked) & hits, 'incomplete all-empty coverage')
    return lines, hits, linked, gap


def solve(rows, starts):
    """Original AND semantics. No inferred link, unjudged mask or alternate move is used."""
    size, used = {}, set()
    for j in sorted(starts, key=lambda x: -len(starts[x])):
        _, _, links, gaps, counter = rows[j]
        if counter is not None or gaps or any(k not in size for _, k in links):
            continue
        size[j] = 1 + sum(size[k] for _, k in links)
        used.update(k for _, k in links)
    roots = sorted(set(size)-used, key=lambda j: (len(starts[j]), -size[j], j))
    return size, roots


def reachability(rows, starts, nodes, solved, roots):
    """Separate a census of all source nodes from the policy reached after tactical cuts."""
    def trace(j):
        seen = set()
        stack = [j]
        while stack:
            k = stack.pop()
            if k in seen:
                continue
            seen.add(k)
            stack.extend(child for _, child in rows[k][2])
        return seen

    live = trace(0)
    bypassed = set(rows) - live
    require(bypassed <= solved.keys(), 'open obligation missing from root trace')
    by_four = []
    links = dict(rows[0][2])
    for w in nodes[0]['order']:
        if w not in links:
            continue
        j = links[w]
        descendants = trace(j)
        by_four.append(dict(white=group([w]), black=group([nodes[j]['black']]), id=j,
                            closed=j in solved, reachable=len(descendants),
                            unresolved=len(descendants - solved.keys()),
                            direct_gaps=len(rows[j][3]),
                            gap_edges=sum(len(rows[k][3]) for k in descendants)))
    return dict(reachable=len(live), reachable_closed=len(live & solved.keys()),
                reachable_maximal_roots=len(set(roots) & live), bypassed_ids=sorted(bypassed),
                root_direct_gaps=len(rows[0][3]), root_links=len(rows[0][2]),
                root_gap_edges=sum(len(rows[k][3]) for k in live), white4=by_four)


def reuse(rows, starts, nodes, solved, hit):
    """Diagnostic only. Same colored board, even across different last White moves."""
    by_parent = {board(p): i for i, p in starts.items()}
    after = {i:board(p + bytes([nodes[i]['black']])) for i, p in starts.items()}
    supplied = defaultdict(int)
    for j, k in after.items():
        supplied[k] |= hit[j]
    targets, borrowed, ordinary = set(), [], set()
    potential = set()
    def has_line(k, p, w):
        # The last White stone on the donor path need not be w.
        return any(supplied.get(k ^ (1 << m), 0) & (1 << m) for m in (*p[1::2], w))
    for j in sorted(starts, key=lambda x: -len(starts[x])):
        _, _, links, gaps, counter = rows[j]
        if counter is not None:
            continue
        ok = True
        for w in gaps:
            k = after[j] | (1 << w)
            targets.add(k)
            if has_line(k, starts[j], w):
                ordinary.add(k)
            elif by_parent.get(k) in potential:
                borrowed.append([j, w, by_parent[k]])
            else:
                ok = False
        for w, sub in links:
            if sub not in potential and not has_line(after[j] | (1 << w), starts[j], w):
                ok = False
        if ok:
            potential.add(j)
    require(set(solved) <= potential, 'lost verified strategy')
    proved_after = {after[j] for j in solved}
    open_after = {after[j] for j in rows if j not in solved}
    return dict(distinct_after_black=len(supplied), solved_after_black=len(proved_after),
                mixed_after_black=len(proved_after & open_after), distinct_direct_gaps=len(targets),
                same_position_tactical=len(ordinary), alternative_links=sorted(borrowed),
                potential_new_parents=sorted(potential-set(solved)))


def audit():
    archive = ROOT/'all-h11'
    nodes, starts, spec = source()
    proposed, judged = (load_index(archive, label) for label in ('h11-full', 'h11-judge'))
    require(judged['profile'] == SCOPE and judged['driver'] == spec['verifier'] and
            judged['referee'] == spec['scope']['referee'], 'external referee identity')
    rows, hits, proposals = {}, {}, {}
    count, raw, facts, gap_histogram = Counter(), Counter(), Counter(), Counter()
    ids = list(starts)
    max_floor = 0
    for part in range(PARTS):
        name = str(part)+'.gz'
        src = proposed['parts'][part]
        before = record(archive/'h11-full'/name, src, True)
        data = record(archive/'h11-judge'/name, judged['parts'][part], True)
        require(data['src'] == src and len(before) == len(data['rows']) == len(ids[part::PARTS]),
                'mismatched input chunk')
        stats = Counter()
        for j, first, last in zip(ids[part::PARTS], before, data['rows'], strict=True):
            require(type(first[0]) is int and type(last[0]) is int and first[0] == last[0] == j
                    and j not in rows, 'crossed or repeated node')
            p = starts[j]
            a = p + bytes([nodes[j]['black']])
            inside = area(a) & ~mask(a)
            frozen = mask(nodes[j]['order'])
            full = FULL ^ mask(a)
            old, offered, original, old_gap = partition(first, nodes, starts, False)
            new, taken, linked, gap = partition(last, nodes, starts, True)
            require(first[2] == last[2] and first[4] == last[4] and original == linked,
                    'links or counter changed in judging')
            require(all(not m & ~old.get(t, 0) for t, m in new.items()), 'unsupported judgment')
            raw.update(branches=1, white=full.bit_count())
            stats.update(branches=1, white=full.bit_count())
            if first[4] is not None:
                raw['counter'] += 1
                stats['counter'] += 1
            else:
                require(gap == old_gap | (offered & ~taken), 'missing rejected reply')
                raw.update(tactical=offered.bit_count(), links=linked.bit_count(), gaps=old_gap.bit_count())
                gap_histogram[str(old_gap.bit_count())] += 1
                stats.update(accepted=taken.bit_count(), linked=linked.bit_count(), missing=gap.bit_count())
                # Keep proposal checks separate from acceptance. The original
                # script's even-prefix prefilter is stricter at exactly ply 35.
                for t, m in old.items():
                    end = len(a) + 2*len(t)
                    max_floor = max(max_floor, end)
                    if end == 35:
                        facts['ply35_prefilter'] += m.bit_count()
                outside = full & ~inside
                facts.update(outside=outside.bit_count(), outside_accepted=(outside & taken).bit_count(),
                             outside_missing=(outside & gap).bit_count(),
                             frozen_missing=(frozen & gap).bit_count(), groups=len(new),
                             direct_incomplete=int(bool(gap)), no_direct_gap=int(not gap))
            hits[j] = taken
            proposals[j], rows[j] = first, last
        # This frozen run had no exclusions or rejected lines. Any future
        # replay with such rows needs its own pinned manifest and reconciliation.
        require(+stats == Counter(data['stats']), 'per-part external receipt totals')
        count.update(stats)
    require(set(rows) == set(starts) and +count == Counter(judged['stats']) and
            +raw == Counter(proposed['stats']) and dict(gap_histogram) == proposed['missing'],
            'whole-run accounting')
    candidate_size, candidate_roots = solve(proposals, starts)
    require(len(candidate_size) == proposed['solved'] and max(candidate_size.values()) == proposed['max']
            and candidate_roots == proposed['roots'], 'proposal summary')
    solved, roots = solve(rows, starts)
    require(sorted(solved) == judged['solved'] and roots == judged['roots'], 'wrong judged closure')
    earliest = min(len(starts[i]) for i in solved)
    shallow = [dict(id=i, path=group(starts[i]), black=group([nodes[i]['black']]),
                    internal_occurrences=solved[i]) for i in sorted(solved) if len(starts[i]) == earliest]
    unresolved_links = [(i, w, k) for i in rows for w, k in rows[i][2] if k not in solved]
    facts.update(unresolved_link_edges=len(unresolved_links),
                 distinct_unresolved_link_children=len({k for _, _, k in unresolved_links}))
    facts['max_attack_floor'] = max_floor
    facts.setdefault('ply35_prefilter', 0)
    return dict(scope=SCOPE, offline_only=True, source=CLAIM, judged_index=INDEX['h11-judge'],
                stats=dict(count), diagnostics=dict(facts), solved=len(solved), roots=len(roots),
                unresolved=len(rows)-len(solved), opening_solved=0 in solved, earliest_ply=earliest,
                earliest=shallow, solved_by_ply=dict(sorted(Counter(len(starts[i]) for i in solved).items())),
                root_trace=reachability(rows, starts, nodes, solved, roots),
                reuse_candidates=reuse(rows, starts, nodes, solved, hits))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--json', action='store_true', help='emit machine-readable report')
    args = parser.parse_args()
    report = audit()
    if args.json:
        print(json.dumps(report, sort_keys=True, ensure_ascii=False, indent=2))
        return
    print('Offline replay of archived H11 decisions. No external referee was run.')
    print('All-empty White edges', report['stats'])
    print('Recursive AND closure', report['solved'], 'closed,', report['unresolved'],
          'open,', report['roots'], 'maximal closed roots. H11 closed:', report['opening_solved'])
    trace = report['root_trace']
    print('Reachable from H11', trace['reachable'], 'including', trace['reachable_closed'],
          'closed. Root direct gaps', trace['root_direct_gaps'])
    print('Shallowest closed positions after ply', report['earliest_ply'])
    for row in report['earliest']:
        print(row['id'], row['path'], '->', row['black'])
    print('Diagnostics', report['diagnostics'])
    print('Potential transpositions only, excluded from closure', report['reuse_candidates'])


if __name__ == '__main__':
    main()
