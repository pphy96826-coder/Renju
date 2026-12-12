"""Independent offline replay of the v63 two-position Black evaluation monitor.

Run from the release root, or supply a review directory and --bundle.
The score transform is an engine heuristic. A review never certifies a subtree.
"""
import argparse
from collections import Counter,defaultdict
from functools import lru_cache
import hashlib
import json
import math
from pathlib import Path
import re

HERE=Path(__file__).resolve().parent
DEFAULT=HERE if (HERE/'v62/result').is_dir() else HERE.parent/'bundle60'
BASE='49b55fd195f86a3d0f8df9b376d544ece98781918c8a9099f161a5e01a615942'
PROFILE='7c560c3fa315acc30e0acdc222796355a3c9ccfe13df10d880b9bcae8f208bfb'
ENGINE='28b47187f8e14e31aa51d55d576b78c0f91593e0902fbee0da3307b3742911b7'
MODEL='2fa08cb15cf240d9533548c3e011b03d46809f6858362e97ee873d0632aa2015'
PLAN='ffd78b7f83992f60bee71a1fa3da17f133a914be6784eed5287bf39ea4c697f4'
REVIEW='3e11ad6d706e94d7d2eea0df70562d84288289048205d9e730cb9be71a032e22'
CHAIN=bytes.fromhex('70517f6d805f437b896181826090719eac74666f8d639d8e7d7e5040')
FIELDS=('p','b','w','rank','root','pressure')
DIRECTIONS=((1,0),(0,1),(1,1),(1,-1))


def require(test,why):
    if not test:
        raise ValueError(why)


def read(path):
    return json.loads(path.read_bytes())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def key(p):
    return p[:2]+bytes(sorted(p[::2]))+b'\xff'+bytes(sorted(p[1::2]))


def coord(v):
    return chr(65+v%15)+str(15-v//15)


def grid(seq):
    return all(type(v) is int and 0<=v<225 for v in seq) and len(seq)==len(set(seq))


def near(v,p):
    for u in p:
        a,b=sorted((abs(v//15-u//15),abs(v%15-u%15)))
        if b<=3 or (b==4 and a in (0,4)):
            return True
    return False


def value(score):
    if score is None:
        return None
    s=str(score)
    if re.fullmatch(r'[+-]M(?:[0-9]+|\*)',s):
        return float(s.startswith('+'))
    if re.fullmatch(r'[+-]?[0-9]+',s):
        v=int(s)/200
        return 1/(1+math.exp(-v)) if v>=0 else math.exp(v)/(1+math.exp(v))
    return None


def difference(x,y):
    if x is None or y is None:
        return None
    return round(x-y,8)


def approx(a,b):
    return (a is None and b is None) or (type(a) in (float,int) and type(b) in (float,int)
        and math.isfinite(a) and abs(a-b)<=1e-15)


def make_lines():
    result={v:[] for v in range(225)}
    for v in range(225):
        for dx,dy in DIRECTIONS:
            row=[]
            for i in range(-5,6):
                x,y=v%15+i*dx,v//15+i*dy
                row.append(15*y+x if 0<=x<15 and 0<=y<15 else -1)
            result[v].append(tuple(row))
    return result


LINES=make_lines()


def streak(stones,v,line):
    n=1
    for step in (-1,1):
        for i in range(1,6):
            if line[5+i*step] not in stones:
                break
            n+=1
    return n


def five(stones,v):
    return any(streak(stones,v,line)>=5 for line in LINES[v])


def four_groups(stones,white,v):
    # One open four has two completions, but counts as one pattern.
    groups=defaultdict(set)
    for line in LINES[v]:
        for i in range(1,6):
            block=frozenset(line[i:i+5])
            if -1 in block or block&white or len(block&stones)!=4:
                continue
            t=next(iter(block-stones))
            if streak(stones|{t},v,line)==5:
                groups[block&stones].add(t)
    return groups


@lru_cache(maxsize=20000)
def black_shape(black,white,v):
    """Local Renju pattern check. Resolve live threes via legal straight-four extensions."""
    if v in black or v in white or not 0<=v<225:
        return 'occupied'
    stones=black|{v}
    sizes=[streak(stones,v,line) for line in LINES[v]]
    if 5 in sizes:
        return 'five'
    if max(sizes)>5:
        return 'overline'
    if len(four_groups(stones,white,v))>=2:
        return 'double-four'
    threes=set()
    for line in LINES[v]:
        for i in range(2,6):
            seq=frozenset(line[i:i+4])
            if -1 in seq or seq&white or len(seq&stones)!=3:
                continue
            ends={line[i-1],line[i+4]}
            if -1 in ends or ends&(stones|white):
                continue
            t=next(iter(seq-stones))
            if any(streak(stones|{t,r},v,line)!=5 for r in ends):
                continue
            if black_shape(stones,white,t)=='legal':
                threes.add(seq&stones)
                if len(threes)>=2:
                    return 'double-three'
    return 'legal'


WINDOWS={frozenset(line[i:i+5]) for lines in LINES.values() for line in lines
         for i in range(1,6) if -1 not in line[i:i+5]}


def threats(a,b):
    return {next(iter(s-a)) for s in WINDOWS if not s&b and len(s&a)==4}


def forced(p):
    b,w=frozenset(p[::2]),frozenset(p[1::2])
    options=threats(w,b)
    return next(iter(options)) if len(options)==1 and not threats(b,w) else None


def counter(p,c,ws):
    b=frozenset(p[::2])|{c}
    w=frozenset(p[1::2])
    win=threats(b,w)
    for t in ws:
        if five(w|{t},t):
            return True
        if not win-{t} and (len(p)>=32 or len(threats(w|{t},b))>=2):
            return True
    return False


def ranking(a,ws):
    require(len(ws)==8 and grid([*a,*ws]) and all(near(w,a) for w in ws),
            'bad rank geometry '+a.hex())


def sample(prior,extras):
    todo=read(prior/'joint.json')['todo']
    roots={bytes.fromhex(h) for h in read(prior/'result/frontier.json')['paths']}
    require(set(todo)=={p.hex() for p in roots},'wrong source frontier')
    groups=defaultdict(dict)
    loads=Counter()
    requests={}
    for root,tails in todo.items():
        h=bytes.fromhex(root)
        for tail in tails:
            q=bytes.fromhex(tail)
            if not q.startswith(h):
                continue
            for i in range(len(h),min(len(q),29),2):
                p=q[:i]
                b,w=q[i:i+2]
                k=key(p)
                a=p+bytes([b])
                requests[key(a)]=a
                groups[k].setdefault((b,w),(p,root))
                loads[k,b,w]+=1
    for x in extras:
        a=bytes.fromhex(x['p'])+bytes([x['move']])
        requests[key(a)]=a
    frozen={}
    for h,ws,_ in read(prior/'result/extra.json'):
        k=key(bytes.fromhex(h))
        if k in requests:
            require(frozen.setdefault(k,ws)==ws,'conflicting source orders')
    return roots,groups,loads,frozen


def selection(roots,groups,loads,frozen,plan):
    # No rank is inferred from the recorded answer. Unexported rows must be
    # ineligible under the pressure rule and incapable of suppressing a pick.
    candidates=[]
    unknown=0
    for k,pairs in groups.items():
        options=[]
        for (b,w),(p,h) in pairs.items():
            ws=frozen.get(key(p+bytes([b])))
            if ws is None:
                require(p not in roots and not CHAIN.startswith(p) and loads[k,b,w]<8,
                        'unranked edge could change sample')
                unknown+=1
            elif w in ws:
                options.append((-loads[k,b,w],ws.index(w)+1,b,w,p,h))
        if not options:
            continue
        count,i,b,w,p,h=min(options)
        if p in roots or CHAIN.startswith(p) or -count>=8:
            candidates.append(dict(p=p.hex(),root=h,b=b,w=w,rank=i,pressure=-count))
    candidates.sort(key=lambda x:(not CHAIN.startswith(bytes.fromhex(x['p'])),
                                  x['p']!=x['root'],-x['pressure'],x['p']))
    require(candidates[:154]==plan,'sample coverage, tie break or pressure changed')
    return dict(eligible=len(candidates),sampled=len(plan),skipped_low_pressure=unknown,
                root_samples=sum(x['p']==x['root'] for x in plan))


def measure(z,p,ms,counts):
    if z is None:
        counts['missing']+=1
        return None
    move=z['move']
    require(z['ms']==ms and type(z['seconds']) in (float,int) and
            math.isfinite(z['seconds']) and z['seconds']>=0,'invalid budget or elapsed time')
    require(grid([*p,move]) and near(move,p) and z['pv'][:1]==[move] and
            grid([*p,*z['pv']]),'bad suggested action or variation '+p.hex())
    require(all(type(z[n]) is int and z[n]>=0 for n in ('depth','sel')), 'bad search depth')
    rate=value(z['eval'])
    require(approx(rate,z['rate']),'changed score or rate')
    counts['scores']+=1
    counts['mate' if rate in (0.,1.) else 'unknown' if rate is None else 'numeric']+=1
    return rate


def stage(row,p,q,names,ms,stats):
    x,y=(row.get(n) for n in names[:2])
    a=measure(x,p,ms,stats)
    b=measure(y,q,ms,stats)
    change=difference(a,b)
    require(approx(row[names[2]],change),'wrong signed score change')
    if x and x['move']==row['b']:
        stats['original_top']+=1
    stats['pairs']+=1
    stats['elapsed']+=sum(z['seconds'] for z in (x,y) if z)
    return change is not None and change>=.20


def check_rows(rows,plan,ranks,folder):
    first,second,third=Counter(original_top=0),Counter(original_top=0),Counter()
    confirmed={}
    for record,requested in zip(rows,plan):
        h=record['p']
        p=bytes.fromhex(h)
        b,w=record['b'],record['w']
        a=p+bytes([b]);q=a+bytes([w])
        require({k:record[k] for k in FIELDS}==requested and len(p)%2==0 and
                len(p)<=28 and p[0]==112 and grid(q) and near(b,p) and near(w,a),
                'wrong review assignment '+h)
        require(type(record['rank']) is int and 1<=record['rank']<=8 and
                ranks[key(a)][record['rank']-1]==w, 'wrong original White rank')
        if (folder/'reviews').exists():
            require(read(folder/'reviews'/(h+'.json'))==record,'partial review changed')
        alert=stage(record,p,q,('before','after','delta'),850,first)
        require(record['alert'] is alert and all((k in record)==alert for k in ('pre2','post2','delta2')),
                'wrong initial trigger or retest')
        hit=alert and stage(record,p,q,('pre2','post2','delta2'),2100,second)
        require(record['confirmed'] is hit,'wrong retest decision')
        options=record['alternatives']
        if not hit:
            require(not options and 'reason' not in record,'replacement without confirmed drop')
            continue
        confirmed[h]=record
        if record['reason']=='forced-or-fixed':
            require(not options,'replaced fixed action')
            third['fixed']+=1
            continue
        require(record['reason']=='excluded' and forced(p)!=b and len(options)<=3,
                'attempted to exclude a forced action')
        require(len({v['seconds'] for v in options})<=1 and
                len({v['move'] for v in options})==len(options),'bad multi-PV grouping')
        third['calls']+=1
        if options:
            third['elapsed']+=options[0]['seconds']
        for option in options:
            c=option['move']
            require(c!=b, 'old action was not excluded')
            measure(option,p,2400,third)
            require(black_shape(frozenset(p[::2]),frozenset(p[1::2]),c)=='legal',
                    'forbidden or terminal replacement '+h+' '+coord(c))
            ws=option['ws']
            require(ws==ranks[key(p+bytes([c]))] and
                    option['miss']==[w for w in ws if w in option['miss']],
                    'unbound candidate ranking or miss list')
            state='counter' if counter(p,c,ws) else 'tested'
            require(option['state']==state, 'inconsistent tactical screen')
            third[state]+=1
    for counts in (first,second,third):
        counts['elapsed']=round(counts['elapsed'],4)
    return first,second,third,confirmed


def routing(folder,prior,confirmed):
    routes=read(folder/'rerouted.json')
    work=read(folder/'route-plan.json')
    require(routes['base']==BASE and set(work)==set(read(prior/'joint.json')['todo']),
            'changed release or reroute coverage')
    risk=[r for r in routes['rows'] if r['risk']]
    require([z['p'] for z in risk]==list(confirmed),'missing or extra reroute')
    paths=[bytes.fromhex(t) for tails in work.values() for t in tails]
    result=[]
    for event in risk:
        h=event['p'];p=bytes.fromhex(h)
        row=confirmed[h];old=event['old'];new=event['new']
        options={z['move']:z for z in row['alternatives'] if z['state']=='tested'}
        alts=event['alternatives']
        require([z['move'] for z in alts]==list(options),'incorrect replacement set')
        for z in alts:
            source=options[z['move']]
            require(z['ws']==source['ws'] and
                    z['miss']==[w for w in source['miss'] if w in z['miss']],
                    'unjustified changed action or new gap on reroute')
        require(old==row['b'] and new!=old and new in options and event['retired'] is True and
                event['leaves']>0 and 'claim' not in event,'working move was not replaced')
        active=[t for t in paths if len(t)>len(p) and key(t[:len(p)])==key(p)]
        require(all(t[len(p)]==new for t in active),'obsolete action on a live route')
        literal=sum(t.startswith(p) for t in active)
        result.append(dict(p=h,old=coord(old),new=coord(new),delta=row['delta'],delta2=row['delta2'],
                           before=row['pre2']['rate'],after=row['post2']['rate'],
                           leaves=event['leaves'],active=len(active),literal=literal))
    return dict(replaced=len(result),active=sum(r['active']>0 for r in result),
                literal=sum(r['literal']>0 for r in result),roots=len(work),tails=len(paths),
                details=result)


def check(bundle,folder,binaries=None):
    prior=bundle/'v62'
    if binaries is not None:
        require(sha(binaries/'pbrain-rapfi')==ENGINE and sha(binaries/'model210901.bin')==MODEL,
                'original search binary or model changed')
    require(sha(prior/'joint.json')=='974b80b4eb08ee6dd4b12a5f2a6bb52f3f306d988d02675b8e2c21c55844d3cd'
            and sha(prior/'result/extra.json')=='9c1cbd1a2db8836213e2b43177102c5eaccdd138f099fddfdc36d0659c12c808'
            and sha(prior/'result/frontier.json')=='9ba9c83c2f1975e0a4a5f001e6779be347333f35d19829cf41ad0cd428a18369',
            'source queue or frozen-order archive changed')
    require(sha(prior/'result/delta.json')==BASE==read(prior/'current.json')['sha256'] and
            read(prior/'current.json')==read(prior/'sealed-result.json') and
            read(bundle/'width8/scope.json')['id']==PROFILE,'wrong reference release')
    spec=read(folder/'review-plan.json')
    data=read(folder/'review.json')
    plan=spec['rows'];rows=data['rows']
    require(spec==dict(base=BASE,profile=PROFILE,delta=.20,scale=200,engine=ENGINE,model=MODEL,rows=plan)
            and data==dict(base=BASE,profile=PROFILE,rows=rows),'incorrect scoring setup or engine')
    require(len(rows)==len(plan)==len({key(bytes.fromhex(r['p'])) for r in plan})==154,
            'wrong or repeated sample')
    alts=[dict(p=z['p'],move=opt['move']) for z in rows for opt in z['alternatives']]
    roots,groups,loads,frozen=sample(prior,alts)
    exported=read(folder/'review-ranks.json')
    trials={z['p']+format(z['b'],'02x') for z in plan}
    replacements={z['p']+format(z['move'],'02x') for z in alts}
    require(set(exported)==trials|replacements and not trials&replacements,'incomplete rank export')
    old=[sum(key(bytes.fromhex(h)) in frozen for h in group) for group in (trials,replacements)]
    for h,ws in exported.items():
        a=bytes.fromhex(h)
        ranking(a,ws)
        require(frozen.setdefault(key(a),ws)==ws,'changed archived rank')
    cohort=selection(roots,groups,loads,frozen,plan)
    x,y,z,hits=check_rows(rows,plan,frozen,folder)
    result=routing(folder,prior,hits)
    files={'review-plan.json':PLAN,'review.json':REVIEW,
        'review-ranks.json':'1463cddb4b76b1c84cd6ecdb9ae4bc34fdca0eb0b13494232b299f9d09e54455',
        'rerouted.json':'be85cfdae5cd0ebaf1f65618340839d23c840f538238ff7a621001ecc6594c8a',
        'route-plan.json':'fd493d32daf9f159ed37b43ce9fd1227c7c85bc7cfdf26610a3ce387afc15021'}
    for name,code in files.items():
        require(sha(folder/name)==code,'archive changed '+name)
    return dict(binary_hashes_checked=binaries is not None,cohort=cohort,initial=x,retest=y,alternatives=z,alerts=y['pairs'],confirmed=len(hits),
                confirmed_roots=sum(z['p']==z['root'] for z in hits.values()),
                rejected_retests=[dict(p=z['p'],drop=z['delta'],drop2=z['delta2']) for z in rows
                                  if z['alert'] and not z['confirmed']],
                frozen_original=old[0],frozen_replacements=old[1],
                exported=len(exported),rerouted=result,sha256=files)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder',nargs='?',type=Path)
    parser.add_argument('--bundle',type=Path,default=DEFAULT)
    parser.add_argument('--binaries',type=Path,help='optional directory containing the original engine and model')
    args=parser.parse_args()
    print(json.dumps(check(args.bundle,args.folder or args.bundle/'v63',args.binaries),indent=2))
