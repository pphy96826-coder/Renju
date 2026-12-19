"""Extend the existing proof forest with cross-parent, last-White exchanges.
Only a complete H35c replay can create an accepted record. Everything in the
scheduling files is provisional, including reported prices and open gaps.
SPDX-License-Identifier: GPL-3.0-only
"""
import argparse,gzip,json
from collections import Counter,defaultdict
from functools import lru_cache
from pathlib import Path
from defense import Replay,accept,atomic,cell,digest,encode,header,need,parsed,raw
from forest import Forest
from harvest import legal
from join33 import img,rebind,terminal_payload
from queue33 import rows
from share_moves import ordered_even,copy_reply
from reuse_status import orient


def mappings(queries):
    by_black=defaultdict(dict)
    for q in sorted(queries):
        for i in range(8):
            z=img(q,i)
            by_black[frozenset(z[::2])].setdefault(frozenset(z[1::2]),q)
    return by_black


def match(index,h):
    """Return actual playable replies leading to this same full position.
    The offer is an even position. The payer of the proof must replay it.
    """
    need(len(h)%2==0,'expected even positions')
    views=index.get(frozenset(h[::2]))
    if not views:return
    white=frozenset(h[1::2])
    for w in sorted(white):
        q=views.get(white-{w})
        if not q:continue
        suffix=h[1::2]
        alt=tuple(p for pair in zip(h[::2],tuple(x for x in suffix if x!=w)+(w,))for p in pair)
        s=rebind(alt[:-1],q)
        from check import symmetry
        response=symmetry(w,s)
        if response not in q and legal(q+(response,)):yield q,response


def candidates(g,goals,paths):
    """Scan only the move and byte index of each real child. No temporary
    plans, generic defenses, or unverified negative results are candidates.
    """
    wanted=set(goals)
    for records in g.plans.values():
        for q,f,children in records:wanted.update(children)
    index=mappings(q for q in wanted if g.t-len(q)>=8 and g.k(q)not in g.true)
    hits={}
    for d in paths:
        if not(d/'summary.json').is_file():continue
        links={}
        for r in rows(d/'roots.jsonl'):
            if r.get('through')!=g.t or not r.get('partial'):continue
            q=parsed(r['head'])
            if len(q)<4 or len(q)+9>g.t:continue
            name=r['partial']
            need(name==Path(name).name,'unsafe fragment name')
            path=d/'partial'/name
            with gzip.open(path,'rb')as f:
                meta=json.loads(f.readline());start=f.tell()
            need(tuple(meta['q'])==q and meta['through']==g.t,'changed partial')
            for point,(offset,size) in meta['parts'].items():
                b=int(point)
                if b<0:continue
                links[q+(b,)]=(path,start+offset,size)
        if not links:continue
        for r in rows(d/'jobs.jsonl'):
            if r.get('through')!=g.t or r.get('result')!='CANDIDATE' or r.get('branch',-1)<0:continue
            q=parsed(r['head'])
            if q not in links:continue
            h=q+parsed(r['reply']);data=links[q]
            need(q[-1]==r['branch'] and len(h)==len(q)+1,'different black choice')
            for actual,move in match(index,h):
                k=g.k(actual)
                if k in hits and hits[k][0]<=data[2]:continue
                hits[k]=(data[2],actual,move,h,data,r['sha256'])
    return hits


def import_candidates(g,hits,judge,dest,log):
    for k,(_,q,w,h,(f,offset,n),sha)in sorted(hits.items()):
        if k in g.true:continue
        with gzip.open(f,'rb')as z:
            z.seek(offset);chunk=z.read(n)
        need(n>0 and len(chunk)==n and chunk[0]==h[-1],'changed fragment')
        data=raw(g.t,h,chunk[1:])
        need(digest(data)==sha,'fragment checksum mismatch')
        chunk=terminal_payload(h[:-2],g.t,h[-2],chunk)
        changed=ordered_even(raw(g.t,h,chunk[1:]),q+(w,),g.t)
        r,buf=copy_reply(changed,q,g.t)
        r.update(exchanged=encode(h))
        accept(r,buf,judge,q,dest/'proofs')
        need(r['result']=='SAFE' and r['verified_nodes']>0,'exchange failed')
        print(json.dumps(r),file=log,flush=True)
        g.known(q,r);g.counts['checked_exchanges']+=1


def schedule(g,goals):
    # Prefer a branch used by parents with a single missing leaf. A shared
    # Black decision is scheduled once, in the orientation of its first hit.
    shares=defaultdict(list)
    view={}
    for q in goals:
        p=g.choose(q)
        view[encode(q)]=dict(kind=p.kind,white=orient(p.source[0],q)if p.kind=='join'else None,
                             price=p.price if p.possible else None,open=len(p.leaves),joins=p.moves,
                             leaves=[encode(x)for x in p.leaves])
        for x in p.leaves:
            shares[g.k(x)].append((len(p.leaves),p.price,q,x))
    def rank(group):
        return (-sum(n==1 for n,c,q,x in group),min(n for n,c,q,x in group),
                -sum(1/n for n,c,q,x in group),-len(group[0][3]),group[0][3])
    agenda=[]
    for group in sorted(shares.values(),key=rank):
        x=group[0][3]
        history=g.costs[g.k(x)]
        agenda.append(dict(head=encode(x),users=len(group),last=sum(a[0]==1 for a in group),
                       min_open=min(a[0]for a in group),trials=len(history),
                       max_visits=max([v[1]for v in history]+[0])))
    return view,agenda


def publish(g,goals,judge,dest,log):
    # Even if a parent is still open, keep any completed direct children.
    touched=set()
    def emit(q,p):
        k=g.k(q)
        if k in touched:return
        touched.add(k)
        if p.price:
            if p.kind=='join':
                for actual,part in zip(p.source[2],p.parts):emit(actual,part)
            return
        if p.kind=='saved':return
        buf=g.witness(p,q,judge,dest,log,root_replay=True)
        if p.kind=='join' and p.h==q:return
        rec,buf=copy_reply(buf,q,g.t)
        accept(rec,buf,judge,q,dest/'proofs')
        need(rec['result']=='SAFE','failed replay of mapped child')
        print(json.dumps(rec),file=log,flush=True)
        g.known(q,rec)
    for q in goals:emit(q,g.choose(q))


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('out',type=Path)
    ap.add_argument('inputs',nargs='+',type=Path)
    ap.add_argument('--through',type=int,default=33,choices=[29,31,33])
    ap.add_argument('--history',type=Path,nargs='+',default=[])
    ap.add_argument('--roots',type=Path,nargs='+',default=[])
    ap.add_argument('--no-exchange',action='store_true')
    ap.add_argument('--no-publish',action='store_true')
    a=ap.parse_args()
    a.out.mkdir(exist_ok=False,parents=True)
    goals=list(dict.fromkeys(parsed(s)for f in a.inputs for s in f.read_text().splitlines()if s.strip()))
    need(goals and all(len(h)%2 and 5<=len(h)<=a.through-8 and legal(h)for h in goals),'invalid targets')
    g=Forest(a.through)
    g.collect(a.roots,a.history,goals,[],True)
    print('index',g.counts,flush=True)
    with Replay()as judge,(a.out/'trials.jsonl').open('x')as log:
        if not a.no_exchange:
            hits=candidates(g,goals,a.roots)
            import_candidates(g,hits,judge,a.out,log)
        plan,agenda=schedule(g,goals)
        atomic(a.out/'plan.json',json.dumps(plan,indent=2).encode())
        atomic(a.out/'agenda.json',json.dumps(agenda,indent=2).encode())
        for n in {0}|{len(parsed(row['head']))for row in agenda}:
            atomic(a.out/('gaps.txt' if not n else 'q%d.txt'%n),
                   ''.join(row['head']+'\n'for row in agenda if not n or len(parsed(row['head']))==n).encode())
        print('open',Counter(len(parsed(r['head']))for r in agenda),'last',sum(r['last']for r in agenda),
              'exchange',g.counts['checked_exchanges'],flush=True)
        if not a.no_publish:publish(g,goals,judge,a.out,log)
    atomic(a.out/'summary.json',json.dumps(dict(targets=len(goals),pending=len(agenda),stats=g.counts)).encode())
    print('done',dict(g.counts),flush=True)
if __name__=='__main__':main()
