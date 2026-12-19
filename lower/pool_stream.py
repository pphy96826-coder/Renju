"""Finite solver queues with live split inputs and optional mirror hints.
No partial, address, stalled search or reflected position is a certificate.
SPDX-License-Identifier: GPL-3.0-only
"""
from collections import deque,Counter
from pathlib import Path
import json,gzip,tempfile
from defense import header,parsed,encode,digest,need
from attack_keys import address
from harvest import legal

def read_seed(folders,token):
    """Use the newest journal of this exact horizon and ordered history.
    Neither failed search counts nor a journal replace a proof or its replay.
    """
    files=(p for d in folders for p in (d/'pieces/ledger'/token,d/'ledger'/token))
    saved=max((p for p in files if p.is_file()),key=lambda p:p.stat().st_mtime_ns,default=None)
    return gzip.decompress(saved.read_bytes()) if saved else None

def excluded_prefixes(path,t):
    """An explicit scheduling preference. Never used by a verifier."""
    if path is None:return frozenset()
    x=frozenset(parsed(l) for l in path.read_text().splitlines() if l.strip())
    need(all(2<=len(q)<t and len(q)%2==0 and legal(q) for q in x),'invalid White prefix')
    return x

def excluded(q,prefixes):
    return bool(prefixes) and any(q[:n] in prefixes for n in range(2,len(q)+1,2))

class SplitInputs:
    """Tail completed *rows*, ignoring a writer's incomplete final line.
    Summary files close their own streams. The caller owns the common set
    of reserved keys, including existing jobs and other input channels.
    """
    def __init__(self,folders,t,covered,max_gap=0,held=(),exclude=()):
        self.exclude=exclude
        self.t=t;self.known=covered;self.ceiling=max_gap;self.held=set(held)
        self.open={Path(p):0 for p in folders}
        self.terminal=False
        self.stats=Counter()
        need(max_gap>=0 and all(p.is_dir()for p in self.open),'missing split directory')
    def pull(self):
        candidates=[]
        for p,pos in list(self.open.items()):
            final=(p/'summary.json').is_file()
            log=p/'roots.jsonl'
            if not log.is_file():
                need(not final,'missing final split log')
                continue
            with log.open('rb')as f:
                f.seek(0,2)
                need(f.tell()>=pos,'split history was truncated')
                f.seek(pos)
                while True:
                    line=f.readline()
                    if not line:break
                    if not line.endswith(b'\n'):
                        need(not final,'truncated final split record')
                        break
                    self.open[p]=f.tell()
                    r=json.loads(line)
                    need(r.get('through')==self.t,'wrong horizon in split stream')
                    self.stats['records']+=1
                    if not r.get('failures'):continue
                    h=parsed(r['head'])
                    need(6<=len(h)<self.t-1 and len(h)%2==0 and legal(h),'bad split history')
                    if excluded(h,self.exclude):
                        self.stats["excluded"]+=1;continue
                    c=[]
                    for item in r['failures']:
                        b=item['black']
                        need(type(b)is int and 0<=b<225,'bad move')
                        q=h+(b,);k=address(q)
                        if k in self.known or k in self.held:
                            self.stats['duplicate']+=1;continue
                        need(legal(q),'bad real Black obligation')
                        c.append((k,q))
                    if self.ceiling and len(c)>self.ceiling:
                        self.stats['wide']+=1;continue
                    if c:candidates.append(c)
                if final:del self.open[p]
        add=[]
        for group in sorted(candidates,key=len):
            for k,q in group:
                if k in self.known:self.stats['duplicate']+=1;continue
                add.append(q);self.known.add(k)
        self.stats['added']+=len(add)
        return add,not self.open

def colours(q):
    return tuple(sorted(q[::2])),tuple(sorted(q[1::2]))

class PairQueue:
    """Give reflected replies to a free worker as soon as their donor
    finishes. Idle workers can also steal unstarted mates without a hint.
    Indexes and pulses always refer to the initial issue list.
    """
    def __init__(self,enable=False):
        self.enable=enable
        self.ready=deque();self.priority=deque()
        self.match={};self.partner={};self.held={};self.active={}
        self.results={};self.stats=Counter();self.prior={}
    def offer(self,q,rec):
        """Index an already checked donor by its intended displaced target.
        No action removes a target. Policy export verifies the original bytes.
        """
        if not self.enable or rec.get('result')!='SAFE' or rec.get('verified_nodes',0)<=0:return
        from offset_axis import mate
        z=mate(q)
        if z is None or colours(z)==colours(q):return
        key=colours(z)
        cost=rec.get('body_bytes',float('inf'))
        if key not in self.prior or cost<self.prior[key][0]:
            self.prior[key]=cost,(q,rec['certificate'],rec['sha256'])
    def append(self,index,q):
        if self.enable:
            from offset_axis import mate
            old=self.prior.get(colours(q))
            if old is not None:
                self.stats['from_previous']+=1
                self.ready.append((index,q,old[1]))
                return
            z=mate(q)
            if z is not None and colours(q)!=colours(z):
                j=self.match.pop(colours(z),None)
                if j is not None:
                    self.stats['pairs']+=1
                    if j in self.results:
                        self.priority.append((index,q,self.results.pop(j)))
                    else:
                        self.partner[j]=index
                        self.held[index]=(j,q)
                    return
                self.match[colours(q)]=index
        self.ready.append((index,q,None))
    def __len__(self):
        return len(self.ready)+len(self.priority)+len(self.held)
    def pop(self):
        if self.priority:job=self.priority.popleft()
        elif self.ready:job=self.ready.popleft()
        else:
            j,(i,q)=self.held.popitem()
            del self.partner[i]
            self.stats['stolen']+=1;job=j,q,None
        i,q,hint=job
        self.active[i]=q
        return job
    def complete(self,index,r):
        q=self.active.pop(index)
        if not self.enable:return
        proof=None
        if r.get('result')=='SAFE' and r.get('verified_nodes',0)>0 and r.get('certificate'):
            proof=(q,r['certificate'],r['sha256'])
        j=self.partner.pop(index,None)
        if j is not None:
            owner,h=self.held.pop(j)
            need(owner==index,'pair mismatch')
            self.priority.append((j,h,proof))
            if proof:self.stats['from_success']+=1
        elif self.match.get(colours(q))==index:
            self.results[index]=proof

def configure(stack,cfg):
    d=Path(stack.enter_context(tempfile.TemporaryDirectory(prefix='hold-pair-')))
    return dict(cfg,MIRROR_POLICY=d/'policy',MIRROR_REPORT=d/'report',MIRROR_FAST=1,MIRROR_TOP=1)

def earlier_sources(records, end):
    """Keep only played, verified positions at the preceding odd horizon.
    This index is deliberately separate from the set of covered positions.
    """
    choices={}
    for r in records:
        if (r.get('through')!=end-2 or r.get('result')!='SAFE'
                or r.get('verified_nodes',0)<=0 or not r.get('certificate')
                or not Path(r['certificate']).is_file()):
            continue
        s=parsed(r['head'])
        if len(s)%2!=1 or not legal(s):continue
        k=address(s)
        rank=(r.get('body_bytes',float('inf')),r['sha256'])
        if k not in choices or rank<choices[k][0]:
            choices[k]=rank,(s,r['certificate'],r['sha256'])
    return {k:v for k,(_,v) in choices.items()}

def horizon_map(s,q):
    """D4 map checked on both complete stone sets. Play order may differ."""
    from attack_keys import VIEWS
    target=colours(q)
    for view in VIEWS:
        if colours(tuple(view[p] for p in s))==target:
            return view[:225]
    raise ValueError('earlier donor has a different position')

def policy(worker,q,src,t,*,sibling=False,earlier=False,exporter='build/export_offset'):
    """Only proposals leave a donor. Worker must independently prove q."""
    from mirror_trials import MAGIC,export
    from offset_axis import mate
    path=worker.settings['MIRROR_POLICY']
    worker.settings['MIRROR_REPORT'].unlink(missing_ok=True)
    path.write_bytes(MAGIC)
    if src is None:return {}
    s,name,sha=src
    perm=None
    if earlier:
        need(not sibling,'ambiguous ordering source')
        perm=horizon_map(s,q)
    elif sibling:
        from nearby import projection
        perm=projection(s,q)
    else:
        z=mate(s)
        need(z is not None and colours(z)==colours(q),'wrong proposed mate')
    data=gzip.decompress(Path(name).read_bytes())
    tag,level,h,_=header(data)
    need(tag==b'H35c' and level==t-2*int(earlier) and h[:-1]==tuple(s)
         and digest(data)==sha,'altered paired source')
    return dict(source=encode(s),source_sha=sha,source_through=level,
                **export(data,path,exe=exporter,top=True,permutation=perm,extra_turns=int(earlier)))

def report(worker):
    fields=worker.settings['MIRROR_REPORT'].read_text().split()
    lookups,hits,virtuals=map(int,fields)
    need(0<=virtuals<=hits<=lookups,'bad mirror counts')
    return dict(lookups=lookups,mirror_hits=hits,virtual_hits=virtuals)
