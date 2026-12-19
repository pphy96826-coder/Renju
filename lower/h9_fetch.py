"""On-demand exchange of exact H8 H9 witnesses, horizon 33 only.
A peer's estimates, failed attempts and reference counts never become evidence.
SPDX-License-Identifier: GPL-3.0-only
"""
from pathlib import Path as P
import json,os,sys,gzip,hashlib,shutil,contextlib,time
from collections import Counter
from defense import need,parsed,encode,cell,header,digest,Replay,accept,atomic
from forest import Forest
from h9_catalog import Catalog,position
from h9_bridge import valid

class Shared(Forest):
    k=staticmethod(position)

def load_graph(goals):
    dirs=lambda pattern:sorted(p.parent for p in P('.').glob(pattern+'/summary.json'))
    g=Shared(33)
    Catalog().snapshot(g,dirs('m[0-9]*h9*'),dirs('mainH9*')+dirs('main[0-9]*c*'),goals)
    return g

def emit(file,obj):
    atomic(file,(json.dumps(obj,separators=(',',':'))+'\n').encode())

def needs(status,file):
    goals=[parsed(q) for q in json.loads(P(status).read_text())['remaining']]
    goals=[q for q in goals if encode(q[:5]) not in ('H8 H9 I9 G7 H10','H8 H9 I10 G10 I8')]
    need(all(5<=len(q)<=21 and len(q)%2 and valid(q) for q in goals),'bad targets')
    g=load_graph(goals);seen={};todo={}
    def visit(q,rank):
        k=g.k(q)
        if seen.get(k,999)<=rank:return
        seen[k]=rank
        plan=g.choose(q)
        if not plan.price:return
        if 7<=len(q)<=21:todo[k]=(rank,q)
        if len(q)>=21:return
        for h,f,children in g.plans.get(k,()):
            if not children:continue
            nxt=rank+int(plan.kind!='join' or f!=plan.source[1])
            if nxt>2:continue
            for x in children:visit(x,nxt)
    for q in goals:visit(q,0)
    heads=[encode(q)for rank,q in sorted(todo.values(),key=lambda v:(v[0],len(v[1]),v[1]))]
    emit(file,heads)
    print(len(heads),'requested',dict(Counter(r for r,q in todo.values())),flush=True)

def read(file):
    heads=list(map(parsed,json.loads(P(file).read_bytes())))
    need(len(heads)<=250000 and all(7<=len(q)<=21 and len(q)%2 and q[:2]==(112,97) and
             len(set(q))==len(q) for q in heads),'bad request')
    return heads

def find(file,out,limit):
    d=P(out);d.mkdir();goals=read(file)
    g=load_graph(goals);hits=[q for q in goals if g.choose(q).price==0]
    print(len(hits),'of',len(goals),'available',dict(Counter(g.choose(q).kind for q in hits)),flush=True)
    emit(d/'hits.json',[encode(q)for q in hits])
    if not limit:return
    n=0;used=0;nodes=0
    with Replay() as check,(d/'joined.jsonl').open('x')as j,(d/'trials.jsonl').open('x')as log:
        for q in hits:
            plan=g.choose(q)
            if plan.kind!='join'and g.true[g.k(q)][0]>128<<20:continue
            if plan.kind=='join':continue
            need(valid(q),'invalid head')
            # Re-use an immutable locally replayed archive without decompression.
            # The other machine still checks its digest, exact header and every move.
            if plan.kind=='saved' and g.true[g.k(q)][2]==q:
                r=g.true[g.k(q)][3];src=P(r['certificate'])
                sha=r['sha256']
                need(src.name==sha+'.bin.gz' and r['verified_nodes']>0,'bad local proof')
                with gzip.open(src,'rb') as z:
                    tag,end,where,_=header(z.readline(220))
                need((tag,end,where[:-1])==(b'H35c',33,q),'changed source')
                path=d/'proofs'/src.name;path.parent.mkdir(exist_ok=True)
                try:os.link(src,path)
                except OSError:shutil.copyfile(src,path)
                rec=dict(head=encode(q),reply=cell(where[-1]),through=33,sha256=sha,
                         certificate=str(path),verified_nodes=r['verified_nodes'])
            else:
                with contextlib.redirect_stdout(sys.stderr):
                    data=g.witness(plan,q,check,d,j,root_replay=True)
                need(data and header(data)[:2]==(b'H35c',33) and header(data)[2][:-1]==q,'bad proof')
                reply=cell(header(data)[2][-1])
                rec=accept(dict(head=encode(q),reply=reply,through=33,sha256=digest(data)),data,check,q,d/'proofs')
            n+=1;used+=P(rec['certificate']).stat().st_size;nodes+=rec['verified_nodes']
            print(json.dumps(rec),file=log,flush=True)
            if used>=limit:break
    print(n,'prepared',used,'bytes',nodes,'replayed',flush=True)
    emit(d/'summary.json',dict(count=n,size=used,nodes=nodes))

def send(out):
    d=P(out);s=json.loads((d/'summary.json').read_bytes());fp=sys.stdout.buffer
    fp.write(json.dumps(s).encode()+b'\n')
    for line in (d/'trials.jsonl').open():
        r=json.loads(line);f=d/'proofs'/(r['sha256']+'.bin.gz')
        m={k:r[k]for k in ['head','reply','sha256','verified_nodes']};m['size']=f.stat().st_size
        fp.write(json.dumps(m).encode()+b'\n')
        with f.open('rb')as src:shutil.copyfileobj(src,fp,length=524288)

def receive(file,out,reserve):
    d=P(out);need(d.name.startswith('mainH9Link') and not d.exists(),'bad destination')
    pending=P('incoming-'+d.name)
    pending.mkdir();(pending/'proofs').mkdir();fp=sys.stdin.buffer
    want=set(read(file));s=json.loads(fp.readline(1024));total=nodes=0
    need(0<=s['count']<=len(want) and 0<=s['size']<=4<<30 and shutil.disk_usage('.').free>s['size']+reserve,'disk reserve')
    with Replay()as check,(pending/'trials.jsonl').open('x')as log:
        for _ in range(s['count']):
            m=json.loads(fp.readline(2048));q=parsed(m['head']);w=parsed(m['reply'])
            need(q in want and len(w)==1 and valid(q+w) and 0<m['size']<=s['size']-total,'invalid requested head')
            want.remove(q)
            n=m['size'];total+=n
            f=pending/'payload'
            with f.open('xb')as stream:
                while n:
                    blk=fp.read(min(524288,n));need(blk,'truncated transfer');stream.write(blk);n-=len(blk)
            with gzip.open(f,'rb')as z:
                first=z.readline(220);need(header(first)[:3]==(b'H35c',33,q+w),'wrong board')
                h=hashlib.sha256(first);size=len(first)
                for b in iter(lambda:z.read(1<<20),b''):
                    h.update(b);size+=len(b)
                need(h.hexdigest()==m['sha256'],'digest changed')
                z.seek(0)
                v=check.frames(size,iter(lambda:z.read(1<<20),b''),first[:-1])[0]
                need(v==m['verified_nodes']>0,'peer replay mismatch');nodes+=v
            rel=P('proofs')/(h.hexdigest()+'.bin.gz')
            f.replace(pending/rel)
            print(json.dumps(dict(head=encode(q),reply=cell(w[0]),through=33,result='SAFE',certificate=str(d/rel),
                       sha256=h.hexdigest(),verified_nodes=v,body_bytes=size-len(first))),file=log)
        log.flush();os.fsync(log.fileno())
    need(not fp.read(1)and total==s['size']and nodes==s['nodes'],'incomplete dataset')
    emit(pending/'summary.json',dict(through=33,positions=s['count'],counts={'SAFE':s['count']},verified_nodes=nodes))
    pending.rename(d)
    print(s['count'],'replayed',nodes,'bytes',total)

if __name__=='__main__':
    op,*args=sys.argv[1:]
    if op=='needs':needs(*args)
    elif op=='find':find(*args[:2],int(args[2]))
    elif op=='send':send(*args)
    elif op=='receive':receive(*args[:2],int(args[2]))
    else:raise ValueError(op)
