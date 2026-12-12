#!/usr/bin/env python3
"""Rebind a frozen E11 strategy to one physical opening, then replay every claim."""
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path
import argparse
import gzip
import hashlib
import json
import time

if __package__:
    from .verify import HERE, PROFILE, audit, guard, must, need, point, reader
else:
    from verify import HERE, PROFILE, audit, guard, must, need, point, reader
from fastverify78.run import replay
from inherit.compact import branching, wins
from reference import ALL, OK, FIVE, bits, completions, judge

SOURCE = HERE.parents[1]/'v76/results/proof76.json.gz'
SHA = '9442fd7955c3226c9e11635ea222d9a68f1205517497c1711ffd1cf6cf8b3cc1'
H8,E11,I7 = 112,64,128
OPENING = bytes([H8,E11,I7])


def coord(s):
    s = s.strip().upper()
    need(2 <= len(s) <= 3 and 'A' <= s[0] <= 'O' and s[1:].isdigit() and 1<=int(s[1:])<=15,
         'expected A1 through O15')
    return (15-int(s[1:]))*15+ord(s[0])-65


def mask(v):
    return sum(1 << x for x in v)


def transform(k,i):
    x,y=i%15,i//15
    if k&1:
        x,y=y,x
    if k&2:
        x=14-x
    if k&4:
        y=14-y
    return 15*y+x


D4 = [bytes([transform(k,x) for x in range(225)]+list(range(225,256))) for k in range(8)]
INV = [next(m for m in D4 if m.translate(z)==D4[0]) for z in D4]


def turn(rows,k):
    """Move positions only. Preserve strategy references and re-sort White keys."""
    if not k:
        return rows
    table=D4[k]
    out=[]
    for b,d,f,*tail in rows:
        row=[table[b],d,table[f] if f>=0 else f]
        if f==-3:
            row.append(tail[0])
            for w,j in sorted((table[w],j) for w,j in zip(tail[1::2],tail[2::2])):
                row.extend((w,j))
        else:
            row.extend(tail)
        out.append(row)
    return out


def opening(w,b=None):
    need(type(w) is int and 0<=w<225 and w!=H8, 'invalid White 2')
    q=bytes([H8,w])
    lock=must(q)
    if b is None:
        b=lock if lock>=0 else next(x for x in (I7,98,126,96) if x!=w)
    need(guard(q,b),'occupied or locked Black 3')
    p=q+bytes([b])
    reader.prefix(p)
    need(any(z[I7]==b for z in D4),'Black 3 outside I7 orbit')
    return p


class Source:
    def __init__(self):
        raw=SOURCE.read_bytes()
        need(hashlib.sha256(raw).hexdigest()==SHA,'different v76 source')
        doc=json.loads(gzip.decompress(raw))
        need(doc['format']=='E11-all-76','wrong source profile')
        self.rows={}
        self.siblings=defaultdict(list)
        for h,t,tag in doc['proofs']:
            a=bytes.fromhex(h)
            q=a if t is not None else a[:-1]
            need(q[:3]==OPENING and len(q)%2==0 and len(set(q))==len(q),'bad source prefix')
            key=reader.key(q)
            need(key not in self.rows,'duplicate source board')
            self.rows[key]=(q,t if t is not None else a[-1])
            if t is not None:
                black=bytes(sorted(q[::2]))
                for w in q[1::2]:
                    self.siblings[black,w].append((q,t))
        need(len(self.rows)==34867,'incomplete frozen source')

    def candidates(self,q):
        # Undo each eligible whole-board isometry. The missing source White
        # stone may replace any one target White, not only its second move.
        # When E11 is already White, only the exact colour sets are possible.
        for k,inv in enumerate(INV):
            if D4[k][I7]!=q[2]:
                continue
            s=q.translate(inv)
            B,W=s[::2],s[1::2]
            if E11 in B:
                continue
            white=[E11] if E11 in W else [W[0],*sorted(W[1:])]
            for x in white:
                donor=bytes(sorted(B)+sorted((set(W)-{x})|{E11}))
                found=self.rows.get(donor)
                if found is None:
                    continue
                src,action=found
                physical=src.translate(D4[k])
                if x==E11:
                    tag='exact' if physical==q else 'reordered'
                else:
                    tag='replace-first' if x==W[0] else 'replace-other'
                if k:
                    tag+='-d4'
                yield tag,D4[k][action] if type(action) is int else turn(action,k)


    def neighbours(self,q,limit):
        # Optional hints only. Require exact Black sets and at least one
        # shared White point. Favour White stones near the Black stones.
        if not limit:
            return
        options=[]
        for k,inv in enumerate(INV):
            if D4[k][I7]!=q[2]:
                continue
            s=q.translate(inv)
            black=bytes(sorted(s[::2]))
            whites=set(s[1::2])
            weights={w:sum(bool(reader.ZONE[w] & (1<<b)) for b in black) for w in whites}
            visited=set()
            for w in sorted(whites):
                for src,t in self.siblings.get((black,w),()):
                    if src in visited:
                        continue
                    visited.add(src)
                    shared=whites.intersection(src[1::2])
                    if len(shared)>=len(whites)-(E11 not in whites) or t[-1][0] in s:
                        continue
                    score=sum(weights[x] for x in shared)
                    options.append((-len(shared),-score,t[-1][1],len(t),k,src,t))
        seen=set()
        for _,_,_,_,k,src,t in sorted(options):
            rotated=turn(t,k)
            sig=tuple(tuple(row) for row in rotated)
            if sig in seen:
                continue
            seen.add(sig)
            yield 'neighbour'+('-d4' if k else ''),rotated
            if len(seen)>=limit:
                break


@dataclass
class Choice:
    d: int
    policy: object
    tag: str
    whites: bytes=b''
    gaps: frozenset=frozenset()
    causes: tuple=()


class Transfer:
    def __init__(self,src,p,neighbours=8):
        need(len(p)==3 and p==opening(p[1],p[2]),'target opening')
        self.src,self.p=src,p
        need(type(neighbours) is int and neighbours>=0,'bad neighbour count')
        self.neighbours=neighbours
        self.memo={}
        self.stats=Counter()

    def leaf(self,q,t,tag):
        self.stats['tactical_attempts']+=1
        try:
            replay(q,t)
        except ValueError:
            return None
        self.stats['tactical_verified']+=1
        return Choice(t[-1][1],t,tag)

    def tactic(self,q,B,W,candidate,tag,reasons):
        b=candidate[-1][0]
        if b in q:
            reasons['occupied']+=1
            return None
        if not guard(q,b):
            reasons['locked_move']+=1
            return None
        result=self.leaf(q,candidate,tag)
        if not result:
            try:
                fixed=branching(B,W,candidate,len(candidate)-1)
            except ValueError:
                fixed=None
            if fixed and fixed!=candidate:
                result=self.leaf(q,fixed,tag+'-rebound')
        if not result:
            reasons['tactic_rejected']+=1
        return result

    def action(self,q,B,W,b,tag,reasons):
        if b in q:
            reasons['occupied']+=1
            return None
        if not guard(q,b):
            reasons['locked_move']+=1
            return None
        if not reader.ZONE[b]&(B|W):
            reasons['outside_black_zone']+=1
            return None
        result=judge(B,W,b)[0]
        if result==FIVE:
            return self.leaf(q,[[b,1,-2]],tag+'-five')
        if result!=OK or len(q)>32:
            reasons['black_foul' if result!=OK else 'ply_limit']+=1
            return None
        T=B|(1<<b)
        if completions(W,T,False):
            reasons['white_immediate']+=1
            return None
        ends=wins(T)&~W
        p=q+bytes([b])
        real=bytearray()
        worst=0
        gaps=set()
        for w in bits(ALL&~(T|W)):
            nxt=p+bytes([w])
            remaining=ends&~(1<<w)
            if remaining:
                lock=must(nxt)
                if lock>=0:
                    remaining&=1<<lock
            if remaining:
                self.stats['implicit']+=1
                worst=max(worst,1)
                continue
            real.append(w)
            choice=self.solve(nxt)
            worst=max(worst,choice.d)
            gaps.update(choice.gaps)
        need(worst or gaps,'empty White node')
        return Choice(0 if gaps else worst+2,b,tag,bytes(real),frozenset(gaps))

    def solve(self,q):
        key=reader.key(q)
        if key in self.memo:
            self.stats['same_colours']+=1
            return self.memo[key]
        B,W=mask(q[::2]),mask(q[1::2])
        reasons=Counter()
        ends=wins(B)&~W
        lock=must(q)
        if lock>=0:
            ends&=1<<lock
        if ends:
            b=next(bits(ends))
            result=self.leaf(q,[[b,1,-2]],'actual-five')
            need(result,'failed actual finish')
            self.memo[key]=result
            return result

        moves={}
        best=None
        for tag,candidate in self.src.candidates(q):
            self.stats['donors']+=1
            if type(candidate) is int:
                moves.setdefault(candidate,tag)
                continue
            result=self.tactic(q,B,W,candidate,tag,reasons)
            if result:
                best=result
                break
        if not best:
            for b,tag in moves.items():
                choice=self.action(q,B,W,b,tag,reasons)
                if not choice:
                    continue
                if not best or len(choice.gaps)<len(best.gaps):
                    best=choice
                if best.d:
                    break
        if not best or not best.d:
            for tag,t in self.src.neighbours(q,self.neighbours):
                self.stats['neighbour_attempts']+=1
                result=self.tactic(q,B,W,t,tag,reasons)
                if result:
                    self.stats['neighbour_successes']+=1
                    best=result
                    break
        if not best:
            best=Choice(0,None,'unresolved',gaps=frozenset([key]),
                        causes=tuple(sorted(reasons)) or ('no_donor',))
        need(not best.d or (best.d%2 and len(q)+best.d<=35),'distance drift')
        self.memo[key]=best
        return best

    def gaps(self,q):
        # Reconstruct a concrete path from this claim, even if the first
        # cached occurrence came from a different same-colour move order.
        seen=set()
        def walk(a):
            k=reader.key(a)
            if k in seen:
                return
            seen.add(k)
            c=self.memo[k]
            if c.d:
                return
            if c.policy is None:
                yield dict(q=a.hex(),moves=' '.join(map(point,a)),why=c.causes)
            else:
                for w in c.whites:
                    yield from walk(a+bytes([c.policy,w]))
        return list(walk(q))

    def certificate(self,claims):
        seen=set()
        rows=[]
        def visit(q):
            k=reader.key(q)
            if k in seen:
                return
            seen.add(k)
            c=self.memo[k]
            need(c.d>0,'open policy in proof')
            if type(c.policy) is int:
                a=q+bytes([c.policy])
                rows.append([a.hex(),None,c.tag])
                for w in c.whites:
                    visit(a+bytes([w]))
            else:
                rows.append([q.hex(),c.policy,c.tag])
        for q in claims:
            visit(q)
        return dict(format=PROFILE,roots=[self.p.hex()],claims=[q.hex() for q in claims],proofs=rows)


def write(path,data):
    raw=json.dumps(data,sort_keys=False,separators=(',',':'),ensure_ascii=False).encode()
    if path.suffix=='.gz':
        raw=gzip.compress(raw,3,mtime=0)
    tmp=path.with_name(path.name+'.part')
    tmp.write_bytes(raw)
    tmp.replace(path)


def apply(src,p,white4,out,jobs=1,neighbours=8):
    start=time.monotonic()
    ws=list(white4)
    need(ws and len(set(ws))==len(ws) and all(0<=w<225 and w not in p for w in ws),
         'expected distinct legal White 4 points')
    transfer=Transfer(src,p,neighbours)
    claims=[]
    routes={}
    distinct=set()
    for w in ws:
        q=p+bytes([w])
        reader.prefix(q)
        c=transfer.solve(q)
        gaps=transfer.gaps(q)
        need(len(gaps)==len(c.gaps),'incorrect gap path count')
        distinct.update(c.gaps)
        if c.d:
            claims.append(q)
        b=c.policy if type(c.policy) is int else c.policy[-1][0] if c.policy else None
        routes[point(w)]=dict(q=q.hex(),black5=point(b) if b is not None else None,
                              source=c.tag,status='verified' if c.d else 'unresolved',
                              absolute_bound=4+c.d if c.d else None,gap_count=len(gaps),gaps=gaps)
    out=Path(out)
    out.mkdir(parents=True,exist_ok=True)
    stem='-'.join(map(point,p))
    result=dict(neighbours=neighbours,opening=' '.join(map(point,p)),source_sha256=SHA,scope=len(ws),verified=0,
                unresolved=len(ws)-len(claims),untested=222-len(ws),routes=routes,
                distinct_gaps=len(distinct),
                stats=dict(transfer.stats),states=len(transfer.memo))
    if claims:
        proof=transfer.certificate(claims)
        cert=out/(stem+'.proof.json.gz')
        staging=out/(stem+'.candidate.json.gz')
        write(staging,proof)
        checked=audit(staging,jobs)
        need(checked['depths']=={q.hex():routes[point(q[-1])]['absolute_bound'] for q in claims},
             'independent all-reply result differs')
        staging.replace(cert)
        write(out/(stem+'.verified.json'),checked)
        result.update(verified=len(claims),proof=cert.name,proof_sha256=checked['sha256'],
                      verification_seconds=checked['seconds'],decisions=checked['decisions'],
                      selected_sources=dict(Counter(r[2] for r in proof['proofs'])))
    result['seconds']=round(time.monotonic()-start,4)
    write(out/(stem+'.routes.json'),result)
    return result


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--white2',required=True,type=coord)
    parser.add_argument('--black3',type=coord)
    parser.add_argument('--white4',required=True,help='comma-separated White 4 cells or all')
    parser.add_argument('--neighbours',type=int,default=8,help='maximum extra tactical hints per open board')
    parser.add_argument('--out',type=Path,default=HERE/'results')
    parser.add_argument('-j',type=int,default=1,help='processes for final independent replay')
    args=parser.parse_args()
    p=opening(args.white2,args.black3)
    ws=bits(ALL & ~mask(p)) if args.white4=='all' else map(coord,args.white4.split(','))
    report=apply(Source(),p,ws,args.out,args.j,args.neighbours)
    print(json.dumps({k:v for k,v in report.items() if k!='routes'},sort_keys=True))
