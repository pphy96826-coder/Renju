"""List single-gap checkpoints from the authenticated H11 all-empty experiment.
Purely hypothetical closure. No search, adjudication or modification of the archive.
"""
from collections import Counter, defaultdict
import json
from allh11 import ROOT, CLAIM, INDEX, SCOPE, PARTS, audit, source, load_index, record, group, board, require


def run():
    report = audit()
    nodes, starts, _ = source()
    folder = ROOT/'all-h11'
    index = load_index(folder, 'h11-judge')
    rows = {}
    for part in range(PARTS):
        block = record(folder/'h11-judge'/(str(part)+'.gz'), index['parts'][part], True)
        for row in block['rows']:
            rows[row[0]] = row
    closed = set(index['solved'])
    dependency, incoming = {}, defaultdict(list)
    for j in sorted(starts, key=lambda i: -len(starts[i])):
        if j in closed:
            continue
        _, _, links, gaps, counter = rows[j]
        require(counter is None, 'counterexample cannot be filled by a proof')
        a = starts[j]+bytes([nodes[j]['black']])
        need = set()
        for w in gaps:
            q = a+bytes([w])
            k = board(q)
            incoming[k].append((j, q))
            need.add(k)
        for _, k in links:
            if k not in closed:
                need.update(dependency[k])
        require(need, 'unexplained open node')
        dependency[j] = need
    require(len(dependency[0]) == report['reuse_candidates']['distinct_direct_gaps'], 'gap inventory')
    leads = defaultdict(list)
    for j, needed in dependency.items():
        if len(needed) == 1:
            leads[next(iter(needed))].append(j)
    targets = []
    for k, parents in leads.items():
        candidates = sorted(incoming[k])
        j, q = candidates[0]
        targets.append(dict(parent=j, p=q.hex(), path=group(q), remaining=35-len(q),
                            incoming=[[i, p.hex()] for i, p in candidates],
                            gain_if_verified=len(parents), would_close=sorted(parents)))
    targets.sort(key=lambda z: (-z['gain_if_verified'], z['p']))
    # A joint selection can additionally unlock positions whose complete
    # dependency set contains multiple selected gaps. Verify by propagation.
    def propagate(assume):
        out = set(closed)
        for j in sorted(dependency, key=lambda i: -len(starts[i])):
            a = starts[j]+bytes([nodes[j]['black']])
            if all(board(a+bytes([w])) in assume for w in rows[j][3]) and all(
                    k in out for _, k in rows[j][2]):
                out.add(j)
        return out-closed
    for t in targets:
        require(propagate({board(bytes.fromhex(t['p']))}) == set(t['would_close']), 'gain mismatch')
    joint = propagate(set(leads))
    require(joint == {j for j, needed in dependency.items() if needed <= leads.keys()},
            'combined gain mismatch')
    return dict(scope=SCOPE, source=CLAIM, judged_index=INDEX['h11-judge'],
                status='hypothetical only, all-empty White continuation required',
                distinct_direct_gaps=len(dependency[0]), targets=targets,
                independent_gain_sum=sum(t['gain_if_verified'] for t in targets),
                gain_if_all_verified=len(joint), joint_would_close=sorted(joint),
                dependencies_le_8=dict(sorted(Counter(len(d) for d in dependency.values() if len(d)<=8).items())))


if __name__ == '__main__':
    print(json.dumps(run(), ensure_ascii=False, indent=2))
