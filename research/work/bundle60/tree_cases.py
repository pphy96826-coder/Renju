"""Release-dependent utilities for the offline width-eight inspector."""
import argparse
from functools import lru_cache
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
parser = argparse.ArgumentParser(description='Build or check a sealed proof-tree snapshot.')
parser.add_argument('version', nargs='?', help='62, v63, … (default: newest sealed snapshot)')
parser.add_argument('--bundle', type=Path,
                    default=HERE if (HERE/'verify8.py').is_file() else HERE.parent/'bundle60',
                    help='proof bundle with check.py and version directories')
parser.add_argument('--out', type=Path, default=HERE, help='directory for the offline page and screenshots')
args=parser.parse_args()
PACKAGE=args.bundle.resolve()
OUTPUT=args.out.resolve()
OUTPUT.mkdir(parents=True,exist_ok=True)
if not (PACKAGE/'verify8.py').is_file():
    parser.error(f'missing proof bundle: {PACKAGE}')
versions=sorted(int(p.name[1:]) for p in PACKAGE.glob('v[0-9]*')
                if p.name[1:].isdigit() and (p/'current.json').is_file() and (p/'sealed-result.json').is_file())
if args.version is not None and not re.fullmatch(r'[vV]?[0-9]+',args.version):
    parser.error('supply a released version number, e.g. 62 or v63')
VERSION=int(args.version.lstrip('vV')) if args.version else max(versions,default=0)
if VERSION<62:
    parser.error('this viewer supports v62 and later snapshots')
sys.path.insert(0,str(PACKAGE))
from cases52 import *
import hashlib
demand(D==PACKAGE,'the loaded check.py belongs to another proof bundle')
PAGE=OUTPUT/f'Tree-v{VERSION}.html'


@lru_cache(maxsize=None)
def current(n):
    base=D/f'v{n}'
    snap=json.loads((base/'current.json').read_bytes())
    label=snap['release']
    demand(label==('integrated' if n==54 else 'result'),f'unexpected release folder v{n}')
    folder=base/label
    if n>=58:
        demand(snap==json.loads((base/'sealed-result.json').read_bytes()), f'unsealed v{n}')
    demand(snap['sha256']==digest(folder/'delta.json'),f'wrong delta digest v{n}')
    if n>=54:
        previous=current(n-1)
        demand(snap['base']==digest(previous/'delta.json')==json.loads((folder/'delta.json').read_bytes())['previous'],
               f'wrong predecessor v{n}')
    return folder


def estimated_positions(delta, pending):
    """Pending search plans are hints only. Never add them to the proof or the frontier."""
    file = D / f'v{VERSION}' / 'joint.json'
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
    demand(sample['base']==delta['previous']==digest(current(59)/'delta.json')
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


def active_identity(rows, p, root_id, profile):
    """Recover the exact subtree identity after a parent merges into a larger certificate."""
    seen = {}
    def walk(q,j):
        demand(j>=0 and len(q)<=34 and len(q)==len(set(q)), 'unresolved proof')
        if j in seen:
            demand(seen[j][0]==key(q), 'bad transposition')
            return seen[j][1]
        z = rows[j]
        if z[0]==0:
            a=q+bytes([z[1]])
            demand(len(z[2])==len(set(z[2]))==len(z[3])==8, 'width')
            payload=dict(black=z[1],order=z[2],children={
                str(w):walk(a+bytes([w]),i) for w,i in zip(z[2],z[3])})
        elif z[0]==1:
            demand(z[1] and len(q)+2*len(z[1])-1<=35,'VCF horizon')
            payload=dict(vcf=z[1])
        else:
            demand(z[0]==2,'new proof status')
            payload=dict(black=z[1],terminal='B five')
        data=json.dumps(payload,sort_keys=True,separators=(',',':')).encode()
        k=hashlib.sha256(bytes.fromhex(key(q)[1])).digest()
        h=hashlib.sha256(profile+k+data).hexdigest()
        seen[j]=(key(q),h)
        return h
    return walk(p,root_id),len(seen)


def case_list(rows, roots, delta, plan, prior):
    """Join receipt identity, old representative rank and the current eight-way parent."""
    load=lambda f: json.loads(f.read_bytes())
    profile=bytes.fromhex(delta['profile'])
    def case(version,h,known_rank,claim=None):
        q=bytes.fromhex(h)
        if claim is None:
            tag=D/f'v{version}'/'joint-issued'
            report=json.loads(gzip.decompress((tag/(h+'.json.gz')).read_bytes()))
            demand(report['closed'] and report['path']==h and report['profile']==delta['profile'],
                   'case lineage')
            claim,=report['proofs']
        g=claim['graph']
        demand(g['path']==list(q) and len(g['nodes'])==claim['nodes'] and
               validate8(g,ranks(g),profile,35).hex()==claim['digest'], 'source proof')
        parent=active_edge(rows,roots,q[:-2])
        demand(parent and parent[1]==q[-2] and parent[2][known_rank-1]==q[-1], 'parent action')
        j=parent[3][known_rank-1]
        demand(j>=0 and rows[j][0] in (0,1,2),'closed path')
        z=rows[j]
        b=z[1][0] if z[0]==1 else z[1]
        identity,n=active_identity(rows,q,j,profile)
        need=[w for w,v in zip(parent[2],parent[3]) if v<0 or rows[v][0]==3]
        return dict(p=list(q),b=b,rank=known_rank,n=n,digest=identity,left=need,
                    version=version,source=claim['digest'],kind=z[0],id=j)
    old=load(D/'v61'/'joint.json')
    h=old['target']
    demand(h=='70607e627d716e5f616f8f5d' and h in load(current(60)/'frontier.json')['paths']
           and key51(h) not in prior, 'historical D9')
    d9=case(61,h,8)
    demand(d9['source']==old['digest'], 'historical digest')
    base=D/f'v{VERSION}'
    spec=load(base/'joint-issued'/'plan.json')
    rec=load(base/'joint.json')
    hs=spec['tasks']
    demand(rec['base']==delta['previous']==digest(current(VERSION-1)/'delta.json') and
           rec['profile']==spec['profile']==delta['profile'] and
           rec['labels']==delta['labels']==['joint-issued'], 'wrong new release')
    retired=set(map(key51,delta.get('replaced',[])))
    direct=set(map(key51,hs))
    demand(set(plan)<=set(prior) and not direct&retired and direct|retired==set(prior)-set(plan)
           and len(retired)==len(delta.get('replaced',[])) and len(direct)==len(hs)
           and sorted(hs)==sorted(delta['closed']),'receipt set')
    events=[case(VERSION,h,prior[key51(h)][1]) for h in hs]
    order={r['p'][1]:i for i,r in enumerate(roots)}
    events.sort(key=lambda x:(order[x['p'][1]],len(x['p']),x['p'],x['rank']))
    # An earlier Black choice can close an already-open parent. Such a
    # certificate is distinct from a direct receipt for an old leaf.
    replacements=[]
    before=current(VERSION-1)
    past={key51(e['path']):e for e in load(before/'edges.json')['open']}
    active={key51(e['path']) for e in load(current(VERSION)/'edges.json')['open']}
    certified=set(map(key51,load(current(VERSION)/'parent-paths.json')))
    earlier=set(map(key51,load(before/'parent-paths.json')))
    promoted=certified-earlier
    gone=set(past)-active-promoted
    demand(earlier<=certified and promoted<=set(past) and active<=set(past)
           and not active&certified and len(gone)==len(set(past))-len(promoted)-len(active),
           'unexplained parent change')
    removed=set(map(key51,delta.get('discarded',[])))
    demand(gone<=removed and not (active|certified)&removed and
           len(removed)==len(delta.get('discarded',[]))==delta.get('bypassed',0),
           'bad retired parent set')
    changes=dict(before=len(prior),after=len(plan),direct=len(events),removed=len(retired),
                 previousOpen=len(past),active=len(active),promoted=len(promoted),bypassed=len(gone))
    if not delta.get('switches'):
        demand(not retired and not gone,'retired a branch without changing strategy')
        return d9,events,replacements,changes

    stage=load(base/'stage.json')
    stats=stage['stats']
    demand(stage['profile']==delta['profile'] and stage['base']==delta['previous']
           and sorted(stats['direct'])==sorted(hs) and sorted(stats['superseded'])==sorted(delta['replaced'])
           and sorted(stats['bypassed'])==sorted(delta.get('discarded',[]))
           and set(map(key51,stats['promoted']))==promoted
           and (stats['remaining'],stats['open'],stats['parents'])==(len(plan),len(active),len(certified)),
           'staged release disagrees with the current tree')
    attached={r['p']:r for r in stage['attached'] if r['kind']=='replace'}
    staged={r['p']:r for r in stage['attached'] if r['kind']=='direct'}
    demand(set(attached)==set(delta['switches']) and set(staged)==set(hs)
           and len(attached)+len(staged)==len(stage['attached']),'incomplete attachments')
    for ev in events:
        h=bytes(ev['p']).hex()
        report=json.loads(gzip.decompress((base/'joint-issued'/(h+'.json.gz')).read_bytes()))
        demand(report['proofs']==[staged[h]['claim']],'staged direct certificate changed')
    all_removed=set()
    all_discarded=set()
    for h,new in delta['switches'].items():
        job=attached[h]; q=bytes.fromhex(h)
        prev=past.get(key(q));up=past.get(key(q[:-2]))
        demand(prev and key(q) in promoted and job['old']==prev['b']!=new
               and up and up['b']==q[-2] and q[-1] in up['order'],'strategy switch parent')
        event=case(VERSION,h,up['order'].index(q[-1])+1,job['claim'])
        demand(event['b']==new and event['source']==event['digest'],'replacement was not adopted')
        # Follow the previous open graph. An identical board may have
        # several incoming paths, so count retired leaves once per parent.
        seen=set();orphans={};discarded=[]
        def walk(p):
            k=key(p)
            if k in seen:return
            seen.add(k)
            if k in gone:
                discarded.append(list(p))
                all_discarded.add(k)
            if k in retired:
                demand(k in prior and k not in plan,'old gap is still active')
                orphans[k]=list(p);all_removed.add(k)
            if k not in past:return
            z=past[k]
            for w in z['need']:
                child=p+bytes([z['b'],w])
                demand(key(child) in past or key(child) in prior,'unexplained old child')
                walk(child)
        walk(q)
        event.update(old=job['old'],oldOrder=prev['order'],removed=list(orphans.values()),
                     discarded=discarded,switched=True)
        replacements.append(event)
    demand(all_removed==retired and all_discarded==gone,'unexplained bypass')
    return d9,events,replacements,changes
