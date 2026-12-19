"""Choose and assemble low-cost real White responses across split runs.
Paths containing UNKNOWN or LIMIT are never certified until every Black reply is
covered. The shared index uses equal colored boards and the same horizon.
The cost function may schedule work, but never decides a proof.
SPDX-License-Identifier: GPL-3.0-only
"""
from pathlib import Path
from functools import lru_cache
from collections import defaultdict,Counter
from dataclasses import dataclass
import gzip,json,sys,tempfile,argparse
from check import cell,symmetry
from defense import atomic,need,digest,encode,parsed,header,raw,Replay,accept
from share_moves import key,copy_reply,transfer,ordered_even
from harvest import legal
from join33 import read_partial,terminal_payload
from queue33 import rows
from split import Assembly
from bank import canonical
from reference import judge, OK, FIVE

def reusable_reply(parent, black, path, offset, size):
    """A one-byte foul marker certifies an edge, never a White response.

    Two permutations can end on the same board with different last moves.
    Keep the marker in its original assembly, where replay tests that move.
    Inspect singleton payloads only on an exact hit. A real White move can
    also be one byte long, for instance when it wins immediately.
    """
    need(size>0 and offset>=0, 'invalid child range')
    if size!=1:return True
    with gzip.open(path,'rb')as stream:
        stream.seek(offset)
        token=stream.read(1)
    need(len(token)==1,'short singleton child')
    rule=judge(sum(1<<x for x in parent[::2]),sum(1<<x for x in parent[1::2]),black)[0]
    if token[0]==254:
        need(rule not in (OK,FIVE),'incorrect foul marker in partial')
        return False
    need(token[0]<225 and token[0] not in parent and token[0]!=black,'invalid singleton reply')
    return rule==OK

def selected_attacks(paths,end,proposals):
    """Only partial assemblies ever query a rejection. Expand those eight
    ways once, then read the entire checked attack list just once.
    Each match compares both complete colour sets and its actual deadline.
    """
    def pair(tokens):
        return tuple(sorted(tokens[::2])),tuple(sorted(tokens[1::2]))
    wanted={}
    for q in set(proposals):
        k=canonical(q,0)
        for t in range(8):
            h=tuple(cell(symmetry(p,t))for p in q)
            wanted[pair(h)]=k
    blocked={}
    if not wanted:return blocked
    for src in paths:
        if (src/'offsets.db').exists():
            from attack_lookup import Lookup
            with Lookup(src)as idx:
                for k in set(wanted.values()):
                    v=idx.get(k)
                    if v is not None and v[3]<=end:
                        need(canonical(v[0],0)==k,'different board in offset table')
                        blocked[k]=min(blocked.get(k,99),v[3])
            continue
        for r in rows(src/'index.jsonl'):
            if r['through']>end:continue
            k=wanted.get(pair(r['head'].upper().split()))
            if k is not None:
                need(k==canonical(parsed(r['head']),0),'mismatched attack')
                blocked[k]=min(blocked.get(k,99),r['through'])
    return blocked

def orbit(q):
    # Necessary only. A hit always requires comparing full canonical sets.
    return len(q),sum((x%15-7)**2+(x//15-7)**2 for x in q[::2]),sum((x%15-7)**2+(x//15-7)**2 for x in q[1::2])
def packed(src,r):
    h=parsed(r['head']);todo=tuple(h+(x['black'],)for x in r['failures'])
    return h,src/'partial'/r['partial'],todo
def decoded(cert):
    data=gzip.decompress(Path(cert['certificate']).read_bytes())
    need(digest(data)==cert['sha256'],'bad saved proof digest')
    return data
@dataclass
class Plan:
    price:float
    kind:str
    h:tuple
    source:object=None
    parts:tuple=()
    leaves:tuple=()
    possible:bool=True
    moves:int=0

class Forest:
    def __init__(self,t):
        self.t=t;self.true={};self.plans=defaultdict(list);self.costs=defaultdict(list)
        self.dead={};self.failed={};self.counts=Counter();self.selected={}
    @lru_cache(262144)
    def k(self,h):return key(h,self.t)
    def known(self,h,r):
        # Old paired trials omitted the transformed size. Reconstruct it
        # only from authenticated bytes. The eventual proof is replayed.
        if 'body_bytes' not in r:
            kind,t,q,body=header(decoded(r))
            need(kind==b'H35c' and t==self.t and q[:-1]==h and
                 (len(parsed(r['head']))%2==0 or cell(q[-1])==r.get('reply')),
                 'mismatched saved reply')
            r['body_bytes']=len(body)
        k=self.k(h)
        if k not in self.true or self.true[k][0]>r['body_bytes']:
            self.true[k]=(r['body_bytes'],'saved',h,r)
    def exchange(self,targets,offers):
        """Reorder two real White moves only if the resulting full board
        and budget coincide. An offer is verified in the assembled proof.
        """
        by_black=defaultdict(dict)
        for q in sorted(targets):
            if self.t-len(q)<8 or self.k(q) in self.true:continue
            for i in range(8):
                z=tuple(symmetry(p,i)for p in q)
                by_black[frozenset(z[::2])][frozenset(z[1::2])]=q,i
        if not by_black:return
        for h,r in offers:
            if len(h)%2:
                if not r.get('reply') or r['reply']=='-':continue
                h=h+parsed(r['reply'])
            views=by_black.get(frozenset(h[::2]))
            if not views:continue
            white=frozenset(h[1::2])
            for last in h[1:-1:2]:
                match=views.get(white-{last})
                if match is None:continue
                q,i=match;k=self.k(q)
                if k in self.true and self.true[k][0]<=r['body_bytes']:continue
                m=next(x for x in range(225)if symmetry(x,i)==last)
                if m in q or not legal(q+(m,)):continue
                self.true[k]=(r['body_bytes'],'exchange',q,(m,h,r))
        self.counts['exchange']=sum(v[1]=='exchange'for v in self.true.values())
    def collect(self,paths,history,goals,black,parts):
        targets=set(goals)
        for g in black:
            for h,t in json.loads((g/'graph.json').read_text())['full'].items():
                if t<=self.t:self.failed[self.k(parsed(h))]=t
        allparts=[];offers=[]
        for p in paths:
            if not (p/'summary.json').exists():continue
            for r in rows(p/'roots.jsonl'):
                if r['through']!=self.t:continue
                h=parsed(r['head'])
                if len(h)<6:continue
                if 'partial'in r:
                    record=packed(p,r);allparts.append(record)
                    self.plans[self.k(h[:-1])].append(record)
                    targets.update(record[-1])
                elif r['result']=='SAFE':self.known(h[:-1],r);offers.append((h,r))
        self.dead.update(selected_attacks(black,self.t,(h for h,_,_ in allparts)))
        for p in history:
            for r in rows(p/'trials.jsonl'):
                # Advice and attacker campaigns can share a horizon suffix.
                if r.get('through')!=self.t or 'result' not in r or 'head' not in r:continue
                h=parsed(r['head'])
                if len(h)<5:continue
                if len(h)%2==0:
                    # A separately verified defense with the White move already
                    # supplied is also a candidate for its predecessor. Require
                    # the complete colored history, then replay at the join.
                    if r['result']=='SAFE':
                        need(r.get('verified_nodes',0)>0 and Path(r['certificate']).is_file(),'missing even witness')
                        self.known(h[:-1],r);offers.append((h,r));self.counts['even_choices']+=1
                    continue
                if r['result']=='SAFE':
                    need(r.get('verified_nodes',0)>0 and Path(r['certificate']).is_file(),'missing saved proof')
                    self.known(h,r);offers.append((h,r))
                else:
                    self.costs[self.k(h)].append((r['result'],r.get('visits',0),p,h))
        self.counts.update(saved=len(self.true),open_plans=len(allparts))
        if parts:
            wanted={self.k(h)for h in targets if self.k(h)not in self.true and self.t-len(h)>=8}
            bags={orbit(h)for h in targets if self.k(h)in wanted}
            for q,f,children in allparts:
                if self.t-len(q)-1<8:continue
                with gzip.open(f,'rb')as fh:
                    desc=json.loads(fh.readline());start=fh.tell()
                need(tuple(desc['q'])==q and desc['through']==self.t,'partial mismatch')
                for move,(offset,size)in desc['parts'].items():
                    b=int(move)
                    if b<0:continue
                    h=q+(b,)
                    if orbit(h)not in bags:continue
                    k=self.k(h)
                    if k not in wanted:continue
                    if k not in self.true or size<self.true[k][0]:
                        if not reusable_reply(q,b,f,start+offset,size):continue
                        self.true[k]=(size,'fragment',h,(f,start+offset,size))
            self.counts['fragments']=sum(v[1]=='fragment'for v in self.true.values())
        self.exchange(targets,offers)
        for k in self.failed:need(k not in self.true,'conflicting outcomes')
    def choose(self,q):
        k=self.k(q)
        if k in self.selected:return self.selected[k]
        if k in self.true:
            size,kind,h,info=self.true[k]
            plan=Plan(0,kind,h,info)
        elif k in self.failed:
            plan=Plan(float('inf'),'blocked',q,possible=False)
        else:
            options=[]
            for h,src,children in self.plans.get(k,()):
                if canonical(h,0)in self.dead:
                    self.counts['black_pruned']+=1;continue
                pieces=tuple(self.choose(x)for x in children)
                if any(not sub.possible for sub in pieces):
                    self.counts['child_blocked']+=1;continue
                unique={self.k(x):x for sub in pieces for x in sub.leaves}
                score=self.offer_cost(h,children,pieces,unique)
                options.append(Plan(score,'join',h[:-1],(h,src,children),pieces,tuple(unique.values()),moves=1+sum(o.moves for o in pieces)))
            if options:plan=min(options,key=lambda x:(x.price,len(x.leaves),x.moves,len(x.parts)))
            else:plan=Plan(self.cost(q),'split',q,leaves=(q,))
        self.selected[k]=plan
        return plan
    def offer_cost(self,h,children,pieces,unique):
        return sum(self.cost(x)for x in unique.values())
    def cost(self,q):
        k=self.k(q);xs=self.costs.get(k,())
        depth=max(0,(self.t-len(q)-10)//2)
        risk=1+min(3,len(xs))*.2
        if xs and all(x[0]=='UNKNOWN'for x in xs):risk*=1.4
        return risk*(1.72**depth)
    def witness(self,plan,q,judge,dest,log,root_replay=False):
        # Only certified roots can be logged. Interior joins may be embedded
        # as raw data if their entire stream will be replayed at the root.
        return self._compose(plan,q,judge,dest,log,root_replay,True)
    def _compose(self,plan,q,judge,dest,log,root_replay,publish):
        k=self.k(q)
        if k in self.true:
            _,kind,h,info=self.true[k]
            if kind=='saved':data=decoded(info)
            elif kind=='exchange':
                m,source,rec=info;data=decoded(rec)
                need(header(data)[2]==source,'exchange source changed')
                data=ordered_even(data,h+(m,),self.t)
                self.counts['reassigned']+=1
            else:
                f,offset,n=info
                with gzip.open(f,'rb')as z:z.seek(offset);payload=z.read(n)
                need(len(payload)==n and payload and payload[0]<225 and payload[0] not in h,'damaged partial child')
                payload=terminal_payload(h[:-1],self.t,h[-1],payload)
                data=raw(self.t,h+(payload[0],),payload[1:])
                self.counts['fragment_reads']+=1
            need(header(data)[2][:-1]==h,'bound to a different board')
            if q!=h:self.counts['mapped']+=1
            return transfer(data,q,self.t)
        need(plan.kind=='join'and plan.price==0,'unfilled decision')
        h,f,children=plan.source
        job=Assembly(h,self.t,1<<20)
        job.spool=tempfile.SpooledTemporaryFile(max_size=job.threshold)
        try:
            todo=read_partial(f,job)
            need(sorted(todo)==sorted(x[-1]for x in children)and len(children)==len(plan.parts),'lost obligation')
            for x,sub in zip(children,plan.parts):
                data=self._compose(sub,x,judge,dest,log,root_replay,not root_replay)
                job.append(x[-1],data)
            if not publish:
                need(job.ready()and not job.fails and job.todo is not None,'incomplete intermediate subtree')
                body=b''.join(job.blocks())
                need(len(body)==job.total,'bad intermediate stream')
                self.counts['embedded']+=1
                return transfer(raw(self.t,h,body),q,self.t)
            rec=job.finalize(judge,dest/'proofs')
            need(rec['result']=='SAFE'and rec['head']==encode(h),'bad joined parent')
            rec.update(head=encode(h[:-1]),reply=cell(h[-1]),restored=len(children))
            print(json.dumps(rec,separators=(',',':')),file=log,flush=True)
            print('joined',encode(h),rec['verified_nodes'],flush=True)
            self.known(h[:-1],rec);self.counts['joins']+=1
            if hasattr(self,'after_check') and h[:-1]==q:
                self.after_check(rec)
                if root_replay:return None
            return transfer(decoded(rec),q,self.t)
        finally:job.close()

def publish(d,end,rec):
    """Only called at an in-process, successful root replay boundary.
    The search keeps the original compressed certificate and publishes one
    immutable batch reference per digest. External imports still use Replay.
    """
    h=parsed(rec['head'])
    if len(h)!=5 or h[:2]!=parsed('H8 H9'):return
    need(end in (31,33) and rec['through']==end and rec['result']=='SAFE' and
         rec['verified_nodes']>0 and rec['body_bytes']>=0,'unexpected published result')
    cert=Path(rec['certificate'])
    need(cert.is_file() and cert.name==rec['sha256']+'.bin.gz','missing checked root')
    tag='joined'+str(end)+'-'+rec['sha256']
    folder=d/('recovered' if end==33 else 'tier31')/tag
    blob=(json.dumps(rec,separators=(',',':'))+'\n').encode()
    dest=folder/'trials.jsonl'
    if not dest.exists():atomic(dest,blob)
    if end==33:
        notice=d/'import'/tag/'trials.jsonl'
        if not notice.exists():atomic(notice,blob)
    print('published',rec['head'],tag,flush=True)

def run(a):
    d=a.d;dest=a.out;dest.mkdir(exist_ok=False,parents=True)
    prefix=str(a.end)
    roots=sorted(d.glob('p'+prefix+'*'))+a.roots
    hist=[p.parent for p in sorted(d.glob('*'+prefix+'*/trials.jsonl'))]
    hist+=[p.parent for p in sorted(d.glob('*'+prefix+'*/pieces/trials.jsonl'))]
    hist+=[p.parent for p in sorted(d.glob('ce*/trials.jsonl'))]
    if a.end==33:hist+=[p.parent for p in sorted(d.glob('def*/trials.jsonl'))]
    hist+=[d/'train/bench02']+a.extra
    goals=[parsed(x)for x in a.inputs.read_text().splitlines()if x]
    need(all(len(x)>=5 and len(x)%2==1 for x in goals),'odd real histories expected')
    graph=Forest(a.end);graph.collect(roots,hist,goals,a.black,not a.no_fragments)
    print('index',dict(graph.counts),flush=True)
    work=[];states=[]
    for q in goals:
        plan=graph.choose(q)
        states.append((q,plan))
        if plan.price and plan.possible:work.extend(plan.leaves)
    work=list({graph.k(x):x for x in work}.values())
    from reuse_status import orient
    report=[dict(head=encode(h),plan=p.kind,price=round(p.price,3)if p.possible else None,
                 white=orient(p.source[0],h)if p.kind=='join'else None,
                 leaves=[encode(x)for x in p.leaves],joins=p.moves)for h,p in states]
    info={encode(x):[dict(result=z,visits=v,prior=p.name,head=encode(h))for z,v,p,h in graph.costs[graph.k(x)]] for x in work}
    atomic(dest/'plan.json',json.dumps(report,separators=(',',':')).encode())
    atomic(dest/'work.json',json.dumps(info,separators=(',',':')).encode())
    atomic(dest/'gaps.txt',''.join(encode(q)+'\n'for q in work).encode())
    print('pending',len(work),'plans',dict(graph.counts),flush=True)
    if not a.prove:return
    notify=getattr(a,'publish',False)
    if notify:
        need(getattr(a,'root_replay',False),'publish requires replay at the root')
        need(all(len(q)==5 and q[:2]==parsed('H8 H9')for q in goals),'expected H9 fifth moves')
        graph.after_check=lambda r:publish(d,a.end,r)
    with Replay()as judge,(dest/'trials.jsonl').open('x')as log:
        for q,plan in states:
            if plan.price!=0:continue
            data=graph.witness(plan,q,judge,dest,log,getattr(a,"root_replay",False))
            if plan.kind=='join'and plan.h==q:continue
            r,data=copy_reply(data,q,a.end)
            accept(r,data,judge,q,dest/'proofs')
            if notify:graph.after_check(r)
            print(json.dumps(r,separators=(',',':')),file=log,flush=True)
    print('finished',dict(graph.counts),flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('d',type=Path);p.add_argument('end',type=int,choices=(29,31,33))
    p.add_argument('inputs',type=Path);p.add_argument('out',type=Path)
    p.add_argument('--extra',nargs='+',type=Path,default=[])
    p.add_argument('--roots',nargs='+',type=Path,default=[])
    p.add_argument('--black',nargs='+',type=Path,default=[])
    p.add_argument('--publish',action='store_true',help='publish each verified B5 directly from this process')
    p.add_argument('--prove',action='store_true');p.add_argument('--no-fragments',action='store_true')
    p.add_argument('--root-replay',action='store_true',help='replay complete root once with all intermediate joins embedded')
    run(p.parse_args())
