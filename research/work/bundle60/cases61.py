"""Rebind older examples to this release; recompute reflected moves from the live tree."""
from cases52 import *


def current53():
    path = D / 'v53'
    return path / json.loads((path / 'current.json').read_bytes())['release']


def current54():
    path = D / 'v54'
    return path / json.loads((path / 'current.json').read_bytes())['release']


def current55():
    path = D / 'v55'
    return path / json.loads((path / 'current.json').read_bytes())['release']


def current56():
    path = D / 'v56'
    pointer = path / 'current.json'
    return path / (json.loads(pointer.read_bytes())['release'] if pointer.exists() else 'result')


def current57():
    path = D / 'v57'
    pointer = path / 'current.json'
    return path / (json.loads(pointer.read_bytes())['release'] if pointer.exists() else 'result')


def current58():
    path = D / 'v58'
    pointer = path / 'current.json'
    return path / (json.loads(pointer.read_bytes())['release'] if pointer.exists() else 'result')


def current59():
    path = D / 'v59'
    pointer = path / 'current.json'
    return path / (json.loads(pointer.read_bytes())['release'] if pointer.exists() else 'result')


def current60():
    path = D / 'v60'
    pointer = path / 'current.json'
    return path / (json.loads(pointer.read_bytes())['release'] if pointer.exists() else 'result')


def current61():
    root = D/'v61'
    pointer = json.loads((root/'current.json').read_bytes())
    folder = root/pointer['release']
    demand(digest(folder/'delta.json')==pointer['sha256'] and
           pointer['base']==digest(current60()/'delta.json'), 'unconfirmed v61')
    return folder


def estimated_positions(delta, pending):
    """Pending search plans are hints only. Never add them to the proof or the frontier."""
    file = D / 'v61' / 'joint.json'
    if not file.exists():
        return {}
    record = json.loads(file.read_bytes())
    demand(record['profile']==delta['profile'] and record['base']==delta['previous']
           and record['labels']==delta['labels'], 'wrong estimate source')
    estimates = {}
    for h, items in record['todo'].items():
        p = bytes.fromhex(h)
        k = key(p)
        demand(k in pending and k not in estimates and isinstance(items, list), 'unknown gap')
        children = set()
        for path in items:
            q = bytes.fromhex(path)
            # Transpositions may move an older white play later in the same line.
            demand(p[:2]==q[:2] and len(p)<=len(q)<=34 and not len(q)%2
                   and len(set(q))==len(q) and max(q)<225
                   and all(set(p[c::2])<=set(q[c::2]) for c in (0,1)), 'unrelated follow-up')
            children.add(key(q))
        estimates[k] = children
    demand(set(estimates)==pending, 'incomplete estimate table')
    return estimates


def ranked_gaps(release):
    """Use one scheduler path per position. A transposition can have different last moves."""
    load = lambda name: json.loads((release / name).read_bytes())
    plan, edges = load('next.json'), load('edges.json')
    frontier = load('frontier.json')
    demand(plan['profile'] == load('delta.json')['profile'], 'wrong plan profile')
    opened = {key51(x['path']): x for x in edges['open']}
    gaps = {}
    for g in plan['groups']:
        demand(len(g['paths']) == len(g['indices']), 'unranked gap')
        for h, index in zip(g['paths'], g['indices']):
            q = bytes.fromhex(h)
            demand(len(q) >= 4 and len(q) % 2 == 0 and type(index) is int
                   and 0 <= index < 8 and key(q) not in gaps, 'invalid next task')
            # Check the representative sequence against each actual parent, not
            # the first route through the DAG discovered during the tree walk.
            for i in range(2, len(q), 2):
                node = opened[key(q[:i])]
                demand(node['b'] == q[i] and q[i+1] in node['need'], 'ranked path')
            demand(node['order'][index] == q[-1], 'last white rank')
            gaps[key(q)] = (list(q), index + 1)
    demand(set(gaps) == set(map(key51, frontier['paths']))
           and len(gaps) == len(frontier['paths']), 'frontier and plan disagree')
    return gaps


def active_edge(rows, roots, q):
    """Return the current explicit Black edge, or None after a change of strategy."""
    row = next((r for r in roots if r['p'] == list(q[:2])), None)
    if not row:
        return None
    i = row['id']
    for j in range(2, len(q), 2):
        if i < 0 or rows[i][0] not in (0, 3):
            return None
        node = rows[i]
        if node[1] != q[j] or q[j+1] not in node[2]:
            return None
        i = node[3][node[2].index(q[j+1])]
    return rows[i] if i >= 0 and rows[i][0] in (0, 3) else None


def reflection(rows, roots):
    """The H9–I8 reflection is local. Neither side's Black 5 or White 6 is fixed."""
    prefix = bytes([112, 97, 98])
    root = active_edge(rows, roots, prefix[:2])
    if not root or root[1] != prefix[2]:
        return []
    transform = (7, 1, -1)
    branch = {w:active_edge(rows, roots, prefix+bytes([w])) for w in root[2]}
    pairs = []
    for w, here in branch.items():
        v = forward(w, transform)
        there = branch.get(v)
        if not here or not there:
            continue
        projected = forward(there[1], transform)
        pairs.append(dict(w=w, donor=v, b=here[1], proposal=projected,
                          same=here[1] == projected, target=here[2], source=there[2],
                          project=[forward(x, transform) for x in there[2]]))
    return pairs


def sweep(rows, roots, add):
    """The 142-way proof is separate from the eight-way projection."""
    doc, _, proofs = universal()
    q = bytes.fromhex(doc['a'])
    node = active_edge(rows, roots, q[:-1])
    if not node or node[0] != 0 or node[1] != q[-1] or node[2] != doc['projection']:
        return None
    children = {}
    for proof in proofs:
        child = bytes(proof['graph']['path'])
        demand(child[:-1] == q and child[-1] not in children, 'sweep prefix')
        children[child[-1]] = len(rows)
        add(proof, supplemental=True)
    n = len(children)
    demand(n == len(doc['order']) and set(children) == set(doc['order']), 'sweep coverage')
    note = (f'黑 {len(q)} {group(q[-1:])} 后，生成区内 {n} 个白应全部通过复验。'
            f'排序器返回 {group(doc["native"])}，其他展示位从已证应手中补入。')
    return dict(p=list(q[:-1]), b=q[-1], c=-2, n=note, native=len(doc['native']),
                order=doc['order'], all=children, t=f'J11 · 全查 {n} 手')


def supplementary(rows, roots, add, profile):
    """Separate OR alternatives. Their incomplete siblings never enter root coverage."""
    base = D / 'v53'
    index = base / 'alternates.json'
    if not index.exists():
        return []
    entries, seen = [], set()
    for alt in json.loads(index.read_bytes()):
        q, b, ws = bytes(alt['p']), alt['b'], alt['ws']
        a = q + bytes([b])
        main = active_edge(rows, roots, q)
        # v53 alternatives become historical when the active parent is solved,
        # the earlier strategy is superseded, or this candidate was promoted.
        if not main or main[0]!=3 or main[1]==b:
            continue
        demand(len(q)==4 and a not in seen and len(set(a))==5
               and max(a)<225, 'unavailable alternate')
        demand(len(ws)==len(set(ws))==8 and not set(a).intersection(ws) and
               all(type(w)==int and 0<=w<225 for w in ws), 'alternate white order')
        seen.add(a)
        path = base / alt['file']
        demand(path.resolve().is_relative_to(base.resolve()), 'unsafe attachment')
        children = {}
        for proof in json.loads(gzip.decompress(path.read_bytes())):
            g = proof['graph']
            p = bytes(g['path'])
            if p[:-1]!=a:
                continue
            w = p[-1]
            demand(w in ws and w not in children and proof['nodes']==len(g['nodes']) and
                   validate8(g,ranks(g),profile,35).hex()==proof['digest'], 'alternate proof')
            children[w] = len(rows)
            add(proof, supplemental=True)
        demand(set(children)==set(alt['solved']) and len(children)==len(alt['solved']),
               'alternate receipts')
        entries.append(dict(p=list(q), b=b, id=len(rows), solved=len(children)))
        rows.append([4, b, ws, [children.get(w,-1) for w in ws]])
    return entries


def paired(rows, roots, profile):
    """Confirm exact color-preserving maps and the completed target receipts."""
    base = D / 'v53'
    path = base / 'paired.json'
    if not path.exists():
        return []
    history = json.loads(path.read_bytes())
    exact = json.loads((base/'exact.json').read_bytes())
    demand(history['profile']==exact['profile']==profile.hex() and
           history['base']==exact['base']==digest(current52()/'delta.json'), 'pair lineage')
    labels = [Path(k).name for k in reversed(history['labels']) if Path(k).name.startswith('pair-issued')]
    examples = []
    for h, hints in history['targets'].items():
        q = bytes.fromhex(h)
        here = active_edge(rows, roots, q)
        if not here or here[0]!=0:
            continue
        demand(exact['targets'].get(h)==hints, 'unknown target')
        paths = [base/k/(h+'.json.gz') for k in labels+['replay']]
        proof = None
        for f in paths:
            if not f.exists():
                continue
            doc = json.loads(gzip.decompress(f.read_bytes()))
            if not doc['closed']:
                continue
            demand(doc['profile']==profile.hex() and doc['path']==h, 'wrong pair task')
            proof, = doc['proofs']
            break
        if not proof:
            continue
        z = proof['graph']
        demand(z['path']==list(q) and proof['nodes']==len(z['nodes']) and
               validate8(z,ranks(z),profile,35).hex()==proof['digest'], 'pair proof')
        target = z['nodes'][0]
        if target.get('black')!=here[1] or target.get('order')!=here[2]:
            continue
        d = next((x for x in hints if x['mapped']==here[1]), None)
        if not d:
            continue
        src, tr = bytes.fromhex(d['src']), d['transform']
        demand(len(src)==len(q) and all({forward(m,tr) for m in q[i::2]}==set(src[i::2])
                                      for i in (0,1)) and
               backward(d['original'],tr)==d['mapped'], 'pair geometry')
        points = [k for k in range(225) if forward(k,tr)==k]
        axes = [points] if len(points)>1 and d['kind']=='reflect' else []
        name = {'reflect':'镜像','rotate':'旋转','translate':'平移'}[d['kind']]
        tip = ('蓝线标出 '+group(points[:1])+'–'+group(points[-1:])+' 镜像轴。') if axes else ''
        text = (f'{tip}盘上 {len(q)} 枚棋子按颜色全部对齐。'
                f'参考盘黑 {group([d["original"]])} 映射到黑 {len(q)+1} {group([here[1]])}。'
                f'目标盘按自己的白应顺序完成复验，共 {proof["nodes"]:,} 个节点。')
        title = f'{group(q[1:2])} · 白 {len(q)} {group(q[-1:])} · 精确{name}'
        donor = active_edge(rows, roots, src)
        jump = list(src) if donor and donor[0]==0 and donor[1]==d['original'] else None
        examples.append(dict(p=list(q), b=here[1], old=d['original'], t=title, n=text, c=-2,
                             ref=[list(src[::2]),list(src[1::2])], target=[list(q[::2]),list(q[1::2])],
                             orig=axes, lines=axes, shift=tr, kind=d['kind'], nodes=proof['nodes'],
                             receipt=proof['digest'], exact=True, src=list(src), jump=jump))
    return examples

def borrowed(rows, roots, delta):
    """Compare the original eight-second gap list, follow-up receipt and actual tree."""
    source, dest = D/'bench60', D/'v60'
    load = lambda f: json.loads(f.read_bytes())
    report = lambda f: json.loads(gzip.decompress(f.read_bytes()))
    sample = load(source/'sample.json')
    evidence = load(dest/'repair-2.json')
    joined = load(dest/'joint.json')
    demand(sample['base']==delta['previous']==digest(current59()/'delta.json')
           and sample['profile']==delta['profile'], 'trial baseline')
    trials = {r['p']:(i*3,r) for i,half in enumerate(sample['parts']) for r in half}
    out = []
    for h in evidence['completed']:
        q = bytes.fromhex(h)
        j, entry = trials[h]
        trial = source/('trial-'+str(j))
        plan = load(trial/'plan.json')
        original = report(trial/(h+'.json.gz'))
        demand(h in plan['tasks'] and plan['secs']==8 and not original['closed']
               and original['path']==h and original['profile']==delta['profile']
               and h in joined['via'] and h in delta['closed'], 'trial or promotion mismatch')
        early = report(dest/'patch-issued2'/(h+'.json.gz'))
        accepted = report(dest/'joint-issued'/(h+'.json.gz'))
        demand(early['closed'] and accepted['closed'] and early['path']==accepted['path']==h
               and early['profile']==accepted['profile']==delta['profile']
               and early['proofs']==accepted['proofs'], 'changed follow-up proof')
        item, = accepted['proofs']
        g = item['graph']
        demand(g['path']==list(q) and item['nodes']==len(g['nodes'])
               and validate8(g,ranks(g),bytes.fromhex(delta['profile']),35).hex()==item['digest'],
               'wrong follow-up certificate')
        top = g['nodes'][0]
        b = top['black']
        action = (q+bytes([b])).hex()
        gap, = [z for z in original['gaps'] if z['a']==action]
        demand(gap['ws']==top['order'] and gap['miss'] and set(gap['miss'])<=set(gap['ws']),
               'changed Black move or White defense set')
        parent = active_edge(rows,roots,q[:-2])
        here = active_edge(rows,roots,q)
        demand(parent and parent[1]==q[-2] and parent[2][entry['rank']-1]==q[-1]
               and here and here[0]==0 and b==here[1] and here[2]==gap['ws'],
               'borrowed line absent from tree')
        origins = []
        for z in entry['sources']:
            if z['black']!=b:
                continue
            u = z['white']
            prev = q[:-1]+bytes([u])
            sibling = active_edge(rows,roots,prev)
            demand(1<=z['rank']<=4 and parent[2][z['rank']-1]==u, 'wrong source sibling')
            origins.append(dict(rank=z['rank'],w=u,jump=bool(sibling and sibling[0]==0 and sibling[1]==b)))
        demand(origins and 5<=entry['rank']<=8, 'missing early-rank proposal')
        out.append(dict(p=list(q),rank=entry['rank'],b=b,origins=origins,old=gap['miss'],
                        n=item['nodes'],digest=item['digest']))
    return sorted(out,key=lambda a:-a['n'])


def new_case(rows, roots, delta, certs):
    load = lambda f: json.loads(f.read_bytes())
    joint = load(D/'v61'/'joint.json')
    h = joint['target']
    q = bytes.fromhex(h)
    report = json.loads(gzip.decompress((D/'v61'/'joint-issued'/(h+'.json.gz')).read_bytes()))
    demand(h == '70607e627d716e5f616f8f5d' and delta['closed']==[h] and
           report['closed'] and report['path']==h and
           report['profile']==joint['profile']==delta['profile'] and
           h in load(current60()/'frontier.json')['paths'] and
           h not in load(current61()/'frontier.json')['paths'], 'new case lineage')
    claim, = report['proofs']
    g = claim['graph']
    demand(g['path']==list(q) and len(g['nodes'])==claim['nodes'] and
           validate8(g,ranks(g),bytes.fromhex(delta['profile']),35).hex()==claim['digest']==joint['digest'],
           'bad v61 proof')
    parent = active_edge(rows,roots,q[:-2])
    here = active_edge(rows,roots,q)
    previous, = [e for e in load(current60()/'edges.json')['open'] if e['path']==q[:-2].hex()]
    demand(parent and parent[0]==3 and parent[1]==previous['b']==q[-2] and
           parent[2]==previous['order'] and here and here[0]==0 and
           here[1]==g['nodes'][0]['black'] and here[2]==g['nodes'][0]['order'], 'wrong case route')
    index = parent[2].index(q[-1])
    entry = parent[3][index]
    demand([entry,claim['digest'],group(q)] in certs, 'different active proof')
    remaining = [w for w,j in zip(parent[2],parent[3]) if j<0 or rows[j][0]==3]
    demand(set(previous['need'])==set(remaining)|{q[-1]} and q[-1] not in remaining,
           'wrong remaining siblings')
    return dict(p=list(q), b=here[1], rank=index+1, n=claim['nodes'], digest=claim['digest'], left=remaining)
