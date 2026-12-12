"""Build the offline width-eight proof viewer and check each parent-to-child navigation path."""
import base64
from tree_cases import *


def build():
    if VERSION==67:
        from build_tree67 import build as build_patch
        return build_patch()
    dest = current(VERSION)

    def obj(name):
        return json.loads((dest / name).read_bytes())

    delta, gaps, report = map(obj, ['delta.json', 'edges.json', 'pressure.json'])
    old = json.loads((current(VERSION-1) / 'pressure.json').read_bytes())
    demand(all(rec['profile']==delta['profile'] for rec in (report,gaps,old,obj('index.json'))),
           'inconsistent rule profiles')
    baseline = {r['h']:r for r in old['rows']}
    covered = set(map(key51, obj('parent-paths.json')))
    pending = set(map(key51, obj('frontier.json')['paths']))
    plan = ranked_gaps(dest)
    estimates = estimated_positions(delta, pending)
    previous = ranked_gaps(current(VERSION-1))
    missing = set(delta['reused'])
    certs, rows, anchor = [], [], {}

    def add(x, bound=False, supplemental=False):
        g = x['graph']
        p, off = bytes(g['path']), len(rows)
        certs.append([off, x['digest'], group(p)])
        seen = set()

        def walk(q, i):
            if i in seen:
                return
            seen.add(i)
            z, k = g['nodes'][i], key(q)
            if 'white' in z and k in covered:
                anchor.setdefault(k, off+i)
            if not i and (bound or k in covered):
                anchor[k] = off
            if 'white' in z:
                a = q + bytes([z['black']])
                for w, j in z['white'].items():
                    walk(a + bytes([int(w)]), j)
        if not supplemental:
            walk(p, 0)
        for z in g['nodes']:
            if 'white' in z:
                links = [off+z['white'][str(w)] for w in z['order']]
                rows.append([0, z['black'], z['order'], links])
            elif 'vcf' in z:
                rows.append([1, z['vcf']])
            else:
                rows.append([2, z['black']])

    def records(directory, name):
        # Resolve every inherited chunk by its content-addressed filename.
        demand(re.fullmatch(r'[a-f0-9]{64}\.json\.gz',name), 'invalid graph part name')
        blob=(directory/name).read_bytes()
        demand(hashlib.sha256(blob).hexdigest()==name[:64], f'corrupt proof part {name}')
        return json.loads(gzip.decompress(blob))

    releases = [current(n) for n in range(VERSION,51,-1)] + [latest(),folder()]
    releases += [D/'width8'/v for v in ['fold4','fold3','fold2','fold1','base']]
    for d in releases:
        if d != dest and not missing:
            break
        for part in json.loads((d/'index.json').read_bytes())['parts']:
            for x in records(d,part['file']):
                if d == dest or x['digest'] in missing:
                    missing.discard(x['digest'])
                    add(x)
    demand(not missing and set(anchor) == covered and len(certs) == delta['roots'],
           'missing maximal proof or parent')
    for x in records(dest,gaps['boundary']['file']):
        add(x, bound=True)
    for x in gaps['open']:
        k = key51(x['path'])
        demand(k not in anchor, 'open and proved simultaneously')
        anchor[k] = len(rows)
        rows.append(None)
    first = len(rows)-len(gaps['open'])
    for x in gaps['open']:
        p = bytes.fromhex(x['path'])
        a, ch = p+bytes([x['b']]), []
        for w in x['order']:
            q = key(a+bytes([w]))
            v = anchor.get(q, -1)
            demand((v < 0) == (q in pending) and (v >= first or v < 0) == (w in x['need']),
                   'gap binding')
            ch.append(v)
        rows[anchor[key(p)]] = [3, x['b'], x['order'], ch]

    roots, seen_wait, solved = [], set(), set()
    for r in report['rows']:
        q = bytes.fromhex(r['h'])
        idx = anchor[key(q)]
        by_parent, groups = {}, []

        def visit(p, j):
            if j < 0:
                return frozenset([key(p)])
            if rows[j][0] != 3:
                return frozenset()
            # A transposed node contributes its missing boards to every incoming
            # line. Union by position, not path, when propagating to each parent.
            if j in by_parent:
                return by_parent[j]
            _, b, ws, links = rows[j]
            direct = sum(v < 0 for v in links)
            need = sum(v < 0 or rows[v][0] == 3 for v in links)
            # Each unresolved parent appears once, including parents with
            # only deeper dependencies. Their direct tasks can transpose.
            groups.append(dict(p=list(p), id=j, direct=direct, need=need))
            pending_here = set()
            for w, child in zip(ws, links):
                pending_here.update(visit(p+bytes([b,w]), child))
            by_parent[j] = frozenset(pending_here)
            return by_parent[j]

        tasks = visit(q, idx)
        closed_root = rows[idx][0] == 0
        demand(closed_root == bool(r['verified']) == (not tasks and not by_parent)
               and closed_root == all(w['solved'] for w in r['white4'])
               and len(rows[idx][2]) == len(r['white4']) == 8
               and group([rows[idx][1]]) == r['black'], 'white-two proof')
        seen_wait.update(tasks)
        demand(len(tasks) == r['pending'] and len(by_parent) == r['blocked'] and
               sum(g['need'] == 1 for g in groups) == r['one'], 'opening count')
        groups.sort(key=lambda g:(not g['direct'],g['need'],len(g['p'])))
        # Follow the queue's order and its selected incoming edge for each gap.
        selected = [(p, rank) for k,(p,rank) in plan.items() if k in tasks]
        demand(all(p[:2] == list(q) for p, _ in selected), 'wrong opening for ranked path')
        paths = [p for p, _ in selected]
        last_ranks = [rank for _, rank in selected]
        six = [i for i,p in enumerate(paths) if len(p)==6]
        # Only one distinct missing board below this node, possibly shared
        # with another route. Keep the actual path through the selected parent
        # even when the scheduler reached the same board via a different line.
        task_ids = {key(bytes(p)):i for i,p in enumerate(paths)}
        costs = [len(estimates[k]) if k in estimates else None for k in task_ids]
        for g in groups:
            remaining = by_parent[g['id']]
            if len(remaining) != 1:
                continue
            j, path = g['id'], bytes(g['p'])
            while j >= 0:
                _, b, ws, links = rows[j]
                w, j = next((w, child) for w, child in zip(ws, links)
                            if child < 0 or child in by_parent)
                path += bytes([b, w])
            demand(key(path) in remaining, 'wrong sole gap')
            g['target'] = list(path)
            g['task'] = task_ids[key(path)]
        prev = baseline[r['h']]
        known = {w['white']:w for w in prev['white4']}
        for i, w in enumerate(r['white4']):
            child = rows[idx][3][i]
            demand(group([rows[idx][2][i]]) == w['white'] and child >= 0 and
                   w['solved'] == (rows[child][0] == 0), 'white-four navigation')
            if w['solved']:
                solved.add(group(q + bytes([rows[idx][1],rows[idx][2][i]])))
            line = by_parent.get(child, frozenset())
            demand(len(line)==w['pending'] and bool(line)!=bool(w['solved']) and
                   line <= tasks, 'wrong count of distinct gaps below white four')
            if line:
                # Use the queue's representative for the rank, even when this
                # white-four line reaches the same board by another sequence.
                w['late'] = sum(plan[k][1] >= 5 for k in line)
                if estimates:
                    w['estimate'] = len(set().union(*(estimates[k] for k in line)))
            prior = known[w['white']]
            w['fresh'] = w['solved'] and not prior['solved']
            w['was'] = prior['pending']
            w['priorBlack'] = prior['black']
        roots.append(dict(p=list(q),id=idx,white=r['white'],black=r['black'],
                          was=prev['pending'],pending=r['pending'],one=r['one'],
                          blocked=r['blocked'],paths=paths,groups=groups,six=six,lastRanks=last_ranks,
                          details=r['white4'], estimates=costs, verified=closed_root))
    demand(seen_wait==pending and len(pending)==delta['missing'] and solved==set(delta['all4']),
           'missing tasks or white-four proof')
    demand(sum(len(r['paths']) for r in roots)==len(plan), 'duplicate gap across openings')
    demand(sum(len(r['groups']) for r in roots)==delta['open'], 'unreachable parent')
    complete = sweep(rows, roots, add)
    examples = paired(rows, roots, bytes.fromhex(delta['profile']))
    exact_paths = {tuple(x['p']) for x in examples}
    examples.extend(x for x in guides(rows, roots) if tuple(x['p']) not in exact_paths)
    axis = reflection(rows, roots)
    alternatives = supplementary(rows, roots, add, bytes.fromhex(delta["profile"]))

    # Include the implicit forced replies in a continuous-four certificate.
    # The longest surviving branch is local to the proof on display.
    depth = {}

    def longest(i):
        if i not in depth:
            z = rows[i]
            if z[0] == 0:
                branches = [longest(c) for c in z[3]]
                winner = max(range(len(branches)), key=branches.__getitem__)
                depth[i] = 2+branches[winner]
                z.extend([winner, depth[i]])
            else:
                depth[i] = 2*len(z[1])-1 if z[0] == 1 else 1
        return depth[i]

    for i,z in enumerate(rows):
        if z[0] == 0:
            longest(i)
    demand(sum(r['verified'] for r in roots) == report['verified'], 'white-two count')
    for r in roots:
        if r['verified']:
            r['plies'] = len(r['p']) + longest(r['id'])
            demand(r['plies'] <= 35, 'opening horizon exceeded')
        for i,w in enumerate(r['details']):
            if w['solved']:
                w['plies'] = 4 + longest(rows[r['id']][3][i])
                demand(w['plies'] <= 35, 'horizon exceeded')
    repairs = borrowed(rows, roots, json.loads((current(60)/'delta.json').read_bytes()))
    newest, additions, replacements, changes = case_list(rows, roots, delta, plan, previous)
    demand(len(repairs)==2 and len(plan)+len(additions)+changes['removed']==len(previous),'version transitions')
    data = dict(version=VERSION,previous=VERSION-1,base=delta['previous'],seal=digest(dest/'delta.json'),
                additions=additions, replacements=replacements, changes=changes, newest=newest, repairs=repairs, alternatives=alternatives, examples=examples, complete=complete, rows=rows, certs=certs, roots=roots, axis=axis)
    encoded = base64.b64encode(gzip.compress(json.dumps(
        data, ensure_ascii=False, separators=(',',':')).encode(),compresslevel=5,mtime=0)).decode()
    page = (HERE/'board.html.in').read_text()
    def split(tasks):
        early = sum(rank <= 4 for _, rank in tasks.values())
        return early, len(tasks)-early

    early, late = split(plan)
    before_a, before_b = split(previous)
    tags = dict(VERSION=VERSION,PREVIOUS=VERSION-1,SEAL=digest(dest/'delta.json'),BASE=delta['previous'],EARLY=early,LATE=late,BEFORE_A=before_a,BEFORE_B=before_b,STAMP=report['utc'],OPEN=delta['open'],TOTAL=f"{delta['missing']:,}",
                COUNT=len(solved),LINES=sum(len(r['details']) for r in roots),
                VERIFIED=sum(r['verified'] for r in roots),ROOTS=len(roots),
                SIX=sum(len(r['six']) for r in roots),PAYLOAD=encoded)
    for tag,value in tags.items():
        page = page.replace('__'+tag+'__',str(value))
    demand(not re.search(r'__[A-Z_]+__',page.split('atob(')[0]), 'unbound page marker')
    PAGE.write_text(page)
    print(PAGE)
    print('standalone board',len(rows),len(certs),'pending',len(pending),'W6',tags['SIX'],
          'rank 1-4',early,'rank 5-8',late,'groups',delta['open'],'W2 solved',tags['VERIFIED'],'W4 solved',len(solved),'new',
          sum(w['fresh'] for r in roots for w in r['details']),
          f'v{VERSION} new cases', len(additions),'changed black moves',len(replacements),'retired tasks',changes['removed'], 'adopted fuzzy examples', len(repairs),'plan estimates',len(set().union(*estimates.values())),
          'one remaining',sum('target' in g for r in roots for g in r['groups']),
          'alternate moves',len(alternatives),'comparisons',len(examples),'extra white replies',len(complete['order']) if complete else 0)


if __name__=='__main__':
    build()
