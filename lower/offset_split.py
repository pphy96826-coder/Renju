"""Rebuild reflected sibling splits. Each applicable black child receives
only a White preference map; no source bytes can enter the target proof.
The target planner independently computes all Black obligations and fouls.
SPDX-License-Identifier: GPL-3.0-only
"""
import gzip,json,argparse,time
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from collections import Counter
from defense import parsed,encode,atomic,raw,need,digest,header,cell
from harvest import legal
from mirror_trials import twin,reflect,ROOT,MAGIC,export
from offset_axis import mate,complements
from attack_keys import address
from book_pressure import masks
from book_probe import allowed
from queue33 import rows
from join33 import terminal_payload

def name(q,t):
    return digest(bytes([t])+bytes(q))+'.gz'

def pick(d,t,plan,tab,whites,depth,count,axis=False,first=None):
    targets={}
    records=json.loads(plan.read_bytes())
    if axis:targets=complements(records,t,whites,depth,first)
    for rec in ([] if axis else records):
        if rec['head']!=encode(ROOT)or (whites and rec['white']not in whites):continue
        for h in rec['leaves']:
            q=parsed(h)
            if q[:5]==ROOT and len(q)in depth and legal(q):
                z=twin(q)
                if z is not None and legal(z)and address(z)!=address(q):targets[address(z)]=q
    covered=set()
    ranked=[]
    for src in sorted(d.glob('p%d*'%t)):
        if not (src/'summary.json').exists():continue
        for r in rows(src/'roots.jsonl'):
            s=parsed(r['head'])
            if r['through']!=t or len(s)-1 not in depth:continue
            covered.add(address(s))
            if 'partial'not in r:continue
            q=targets.get(address(s[:-1]))
            if not q:continue
            # The source must match the particular orientation of the requested twin.
            # Only exact suffixes are used here; do not guess the direction of a displacement.
            if axis:
                # Keep both actual histories. No inverse coordinates inferred
                # from the color-set key alone. Other frames are skipped.
                z=mate(s)
                if z is None or address(z[:-1]) not in q or not legal(z):continue
                q=z[:-1]
            elif s[:-1]!=twin(q):continue
            w=reflect(s[-1])
            if w is None or w not in allowed(q,tab)or not legal(q+(w,)):continue
            if len(r['failures'])>=r['exceptions']:continue
            z=q+(w,)
            ranked.append((len(r['failures']),s,z,src/'partial'/r['partial']))
    result=[];choices=Counter()
    for n,s,z,f in sorted(ranked):
        tag=address(z[:-1])
        if address(z)in covered or choices[tag]>=count:continue
        covered.add(address(z));choices[tag]+=1
        result.append((n,s,z,f))
    return result

def prepare(t,dest,job):
    n,s,z,f=job
    need(mate(s)==z,'unmatched displacement')
    info=dict(source=encode(s),target=encode(z),open=n,bytes=0,available=0,clip=0,missing=0)
    with gzip.open(f,'rb')as fh:
        meta=json.loads(fh.readline())
        need(tuple(meta['q'])==s and meta['through']==t,'unknown source')
        start=fh.tell()
        for v,(pos,size)in sorted(meta['parts'].items(),key=lambda it:it[1][0]):
            b=int(v)
            if b<0:continue
            move=reflect(b)
            if move is None:info['clip']+=1;continue
            fh.seek(start+pos)
            piece=fh.read(size)
            need(size>0 and size==len(piece),'truncated source')
            if piece[0]>=225 or reflect(piece[0])is None:
                info['missing']+=1;continue
            if size>50000000:
                info['missing']+=1;continue
            piece=terminal_payload(s,t,b,piece)
            x=s+(b,piece[0])
            if not legal(x):continue
            src=raw(t,x,piece[1:])
            atomic(dest/'sources'/name(z+(move,),t),gzip.compress(src,compresslevel=1,mtime=0))
            info['bytes']+=len(src);info['available']+=1
    return info

def pairs(src,folder,t):
    """Include all mapped Black child jobs actually issued, including failures."""
    cfg=json.loads((src/'settings.json').read_bytes())
    need(cfg['through']==t and cfg['offset_source']==digest((folder/'report.json').read_bytes()),'unbound input')
    seen=set();data=[]
    for r in rows(src/'jobs.jsonl'):
        if r.get('branch',-1)<0:continue
        z=parsed(r['head'])
        need(r['through']==t and r['branch']==z[-1] and legal(z),'bad target')
        path=folder/'sources'/name(z,t)
        # The running pool can answer by exact transposition before consulting
        # the source. Retest these jobs too, so neither arm inherits a hit.
        if r.get('shared_from'):
            need(r['visits']==0 and r['result']=='CANDIDATE' and
                 address(parsed(r['shared_from']))==address(z),'false transposition')
        else:
            need(bool(r.get('offset_checked'))==path.is_file(),'inconsistent mapping')
        if not path.is_file():continue
        need(mate(z) is not None,'unmappable covered target')
        need(z not in seen,'duplicate target')
        seen.add(z)
        doc=gzip.decompress(path.read_bytes())
        s=mate(z)
        need(s and header(doc)[2][:-1]==s and len(doc)==r.get('offset_bytes',len(doc)),'bad source')
        data.append((s,z,doc))
    return sorted(data,key=lambda item:(len(item[2]),item[1]))

def propose(folder,enginepath,q,t,checker):
    """Reset the map on every branch. A failed source replay aborts the job."""
    before=time.monotonic()
    f=folder/'sources'/name(q,t)
    if not f.is_file():
        enginepath.write_bytes(MAGIC)
        return {}
    data=gzip.decompress(f.read_bytes())
    s=mate(q)
    need(s is not None and header(data)[2][:-1]==s,'wrong sibling')
    checker.check(data,s,t)
    desc=export(data,enginepath,top=True)
    return dict(offset_checked=1,offset_bytes=len(data),offset_saved=desc['kept'],
                offset_seconds=round(time.monotonic()-before,6))

def main(a):
    start=time.monotonic()
    table=masks([a.mask],a.t,3)
    restrict=set(parsed(' '.join(a.first))) if a.first else None
    options=pick(a.d,a.t,a.plan,table,a.white,a.depth,a.width,a.axis,restrict)
    print('potential',len(options),'gaps',Counter(cell(z[5])for n,s,z,f in options),flush=True)
    chosen=[p for p in options if p[0]<=a.max_gaps][:a.limit]
    print('selected',len(chosen),'examples',[(encode(s[5:]),encode(z[5:]),n)for n,s,z,f in chosen[:6]],flush=True)
    if not chosen:return
    a.out.mkdir()
    with ThreadPoolExecutor(a.jobs)as pool:
        info=list(pool.map(lambda job:prepare(a.t,a.out,job),chosen))
    atomic(a.out/'report.json',json.dumps(info,indent=1).encode())
    atomic(a.out/'split.txt',''.join(encode(z)+'\n'for n,s,z,f in chosen).encode())
    print('children',sum(r['available']for r in info),'bytes',sum(r['bytes']for r in info),'seconds',round(time.monotonic()-start,3),flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('d',type=Path);p.add_argument('t',type=int,choices=(31,33));p.add_argument('plan',type=Path)
    p.add_argument('mask',type=Path);p.add_argument('out',type=Path)
    p.add_argument('--depth',nargs='+',type=int,default=[7])
    p.add_argument('--axis',action='store_true',help='allow other fifth moves and diagonal anchors')
    p.add_argument('--first',nargs='+',help='choose target fifth moves in the plan')
    p.add_argument('--white',nargs='+')
    p.add_argument('--width',type=int,default=1)
    p.add_argument('--max-gaps',type=int,default=32)
    p.add_argument('--limit',type=int,default=24)
    p.add_argument('--jobs',type=int,default=4)
    main(p.parse_args())
